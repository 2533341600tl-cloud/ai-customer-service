"""
流式输出服务
支持 SSE (Server-Sent Events) 格式的流式响应
"""
import asyncio
import json
import logging
from typing import AsyncGenerator, Optional, Dict, Any

logger = logging.getLogger(__name__)


class StreamingService:
    """流式输出管理"""

    @staticmethod
    async def stream_llm_response(
        messages: list,
        provider: str,
        model: str,
        **kwargs,
    ) -> AsyncGenerator[str, None]:
        """
        流式调用 LLM，逐 token 返回 SSE 事件

        事件格式:
            data: {"type": "thinking", "content": "..."}
            data: {"type": "token", "content": "..."}
            data: {"type": "references", "data": [...]}
            data: {"type": "done"}
            data: {"type": "error", "message": "..."}
        """
        try:
            if provider == "openai":
                async for event in _stream_openai(messages, model, **kwargs):
                    yield event
            elif provider == "qwen":
                async for event in _stream_qwen(messages, model, **kwargs):
                    yield event
            elif provider == "ollama":
                async for event in _stream_ollama(messages, model, **kwargs):
                    yield event
            else:
                yield _sse_event("error", message=f"Unknown provider: {provider}")
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield _sse_event("error", message=str(e))

    @staticmethod
    def format_sse(data: dict) -> str:
        """格式化为 SSE 规范的事件字符串"""
        return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _sse_event(event_type: str, **kwargs) -> str:
    """生成单个 SSE 事件"""
    payload = {"type": event_type, **kwargs}
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


async def _stream_openai(messages: list, model: str, **kwargs) -> AsyncGenerator[str, None]:
    """OpenAI 流式调用"""
    from openai import AsyncOpenAI
    from app.config import settings

    client = AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_API_BASE,
    )

    stream = await client.chat.completions.create(
        model=model,
        messages=messages,
        stream=True,
        temperature=kwargs.get("temperature", 0.3),
        max_tokens=kwargs.get("max_tokens", 2048),
    )

    async for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            token = chunk.choices[0].delta.content
            yield _sse_event("token", content=token)

    yield _sse_event("done")


async def _stream_qwen(messages: list, model: str, **kwargs) -> AsyncGenerator[str, None]:
    """通义千问流式调用"""
    import httpx
    from app.config import settings

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
            headers={
                "Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "input": {"messages": messages},
                "parameters": {
                    "result_format": "message",
                    "incremental_output": True,
                    "temperature": kwargs.get("temperature", 0.3),
                },
            },
            timeout=60,
        )
        response.raise_for_status()

        # 通义千问的流式响应是分段的 JSON
        for line in response.iter_lines():
            if line.startswith("data:"):
                data = json.loads(line[5:])
                if "output" in data and "choices" in data["output"]:
                    content = data["output"]["choices"][0].get("message", {}).get("content", "")
                    if content:
                        yield _sse_event("token", content=content)
                if data.get("output", {}).get("finish_reason") == "stop":
                    break

    yield _sse_event("done")


async def _stream_ollama(messages: list, model: str, **kwargs) -> AsyncGenerator[str, None]:
    """Ollama 流式调用"""
    import httpx
    from app.config import settings

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            f"{settings.OLLAMA_HOST}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": True,
                "think": False,
                "options": {
                    "temperature": kwargs.get("temperature", 0.3),
                },
            },
            timeout=120,
        )
        response.raise_for_status()

        async for line in response.aiter_lines():
            if line:
                data = json.loads(line)
                if "message" in data and data["message"].get("content"):
                    yield _sse_event("token", content=data["message"]["content"])
                if data.get("done"):
                    break

    yield _sse_event("done")
