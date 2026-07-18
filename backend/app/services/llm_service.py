"""
LLM 调用服务
封装对 OpenAI / 通义千问 / Ollama 的调用
"""
import logging
from typing import AsyncGenerator, List, Dict
from app.config import settings
from app.core.streaming import StreamingService

logger = logging.getLogger(__name__)


class LLMService:
    """LLM 统一调用接口"""

    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model = self._get_model()

    def _get_model(self) -> str:
        if self.provider == "openai":
            return settings.OPENAI_MODEL
        elif self.provider == "qwen":
            return settings.QWEN_MODEL
        elif self.provider == "ollama":
            return settings.OLLAMA_MODEL
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    async def chat(
        self,
        prompt: str,
        history_messages: List[Dict[str, str]] = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        """
        非流式调用 LLM

        Args:
            prompt: 完整的 Prompt（含系统指令、参考资料、历史、问题）
            history_messages: 历史消息（备用）
            temperature: 生成温度
            max_tokens: 最大输出 token 数

        Returns:
            LLM 生成的完整回答文本
        """
        messages = self._build_messages(prompt, history_messages)

        try:
            if self.provider == "openai":
                return await self._chat_openai(messages, temperature, max_tokens)
            elif self.provider == "qwen":
                return await self._chat_qwen(messages, temperature, max_tokens)
            elif self.provider == "ollama":
                return await self._chat_ollama(messages, temperature, max_tokens)
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise RuntimeError(f"AI 服务暂时不可用，请稍后重试：{str(e)}")

    def chat_stream(
        self,
        prompt: str,
        history_messages: List[Dict[str, str]] = None,
        temperature: float = 0.3,
    ) -> AsyncGenerator[str, None]:
        """
        流式调用 LLM，返回异步生成器

        每个事件为 SSE 格式字符串
        """
        messages = self._build_messages(prompt, history_messages)
        return StreamingService.stream_llm_response(
            messages=messages,
            provider=self.provider,
            model=self.model,
            temperature=temperature,
        )

    def _build_messages(
        self,
        prompt: str,
        history_messages: List[Dict[str, str]] = None,
    ) -> List[Dict[str, str]]:
        """
        构建 LLM 消息列表
        格式：[{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]
        """
        messages = [{"role": "user", "content": prompt}]

        # 如果支持 system role，也可以将系统指令拆分
        if self.provider in ("openai", "ollama"):
            # 将系统指令从 prompt 中提取（prompt 中已内嵌，这里保持简洁）
            pass

        return messages

    async def _chat_openai(self, messages: list, temperature: float, max_tokens: int) -> str:
        """OpenAI 非流式调用"""
        from openai import AsyncOpenAI
        client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_API_BASE,
        )
        resp = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content

    async def _chat_qwen(self, messages: list, temperature: float, max_tokens: int) -> str:
        """通义千问非流式调用"""
        import httpx
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                headers={
                    "Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "input": {"messages": messages},
                    "parameters": {
                        "result_format": "message",
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                },
            )
            data = resp.json()
            return data["output"]["choices"][0]["message"]["content"]

    async def _chat_ollama(self, messages: list, temperature: float, max_tokens: int) -> str:
        """Ollama 非流式调用"""
        import httpx
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{settings.OLLAMA_HOST}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "think": False,
                    "options": {"temperature": temperature},
                },
            )
            data = resp.json()
            return data["message"]["content"]
