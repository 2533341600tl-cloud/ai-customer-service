"""
RAG 服务：完整的检索增强生成流程
这是整个系统的核心服务
"""
import logging
from typing import List, Optional, Dict, Tuple
from app.config import settings
from app.core.embedding import get_embedding, BaseEmbedding
from app.core.keyword_retriever import keyword_retrieve
from app.core.vector_store import vector_store
from app.core.prompt_templates import (
    build_rag_prompt,
    build_direct_chat_prompt,
    build_intent_classify_prompt,
    build_followup_prompt,
    format_references_for_response,
)
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)


class RAGService:
    """
    RAG (Retrieval-Augmented Generation) 核心服务

    流程：
    0. 意图识别（轻量分类，标注会话）
    1. 用户问题向量化 (Embedding)
    2. 向量检索相似知识片段 (Retrieval)
    3. 拼接 Prompt（知识片段 + 历史对话 + 问题）
    4. 调用 LLM 生成回答 (Generation)
    5. 返回回答 + 引用来源
    """

    INTENT_MAP = {
        "product_inquiry": "产品咨询",
        "after_sales": "售后服务",
        "complaint": "投诉",
        "other": "其他",
    }

    def __init__(self):
        self.embedding_service: BaseEmbedding = get_embedding()
        self.llm_service = LLMService()

    async def classify_intent(self, query: str) -> Tuple[str, str]:
        """
        意图分类：在 RAG 检索前对用户问题分类

        Returns:
            (intent_code, intent_label) 如 ("after_sales", "售后服务")
        """
        prompt = build_intent_classify_prompt(query)
        try:
            result = await self.llm_service.chat(prompt, temperature=0.1)
            code = result.strip().lower()
            # 规范化输出
            for valid_code in self.INTENT_MAP:
                if valid_code in code:
                    return valid_code, self.INTENT_MAP[valid_code]
            return "other", "其他"
        except Exception as e:
            logger.warning(f"Intent classification failed: {e}, defaulting to 'other'")
            return "other", "其他"

    async def answer(
        self,
        query: str,
        history_messages: List[Dict[str, str]] = None,
        stream: bool = True,
        classify_intent: bool = True,
    ) -> Dict:
        """
        完整的 RAG 问答流程

        Args:
            query: 用户问题
            history_messages: 历史对话 [{"role": "user/assistant", "content": "..."}]
            stream: 是否流式输出
            classify_intent: 是否进行意图分类

        Returns:
            {
                "answer": str,
                "references": [...],
                "stream": AsyncGenerator,
                "intent": str,        # 意图代码
                "intent_label": str,  # 意图中文标签
            }
        """
        # 0. 意图分类（轻量级，可在检索前完成）
        intent_code = "other"
        intent_label = "其他"
        if classify_intent:
            intent_code, intent_label = await self.classify_intent(query)

        # 1. 向量检索；本地开发无可用 Embedding 时允许降级为普通 LLM 对话
        retrieved_chunks = []
        retrieval_error = ""
        try:
            retrieved_chunks = await self._retrieve(query)
        except Exception as e:
            retrieval_error = str(e)
            logger.warning(f"Knowledge retrieval failed: {e}")
            retrieved_chunks = keyword_retrieve(query)
            if not retrieved_chunks and not settings.DIRECT_LLM_FALLBACK:
                raise

        if not retrieved_chunks:
            if settings.DIRECT_LLM_FALLBACK:
                prompt = build_direct_chat_prompt(query, history_messages, retrieval_error)
                if stream:
                    return {
                        "answer": None,
                        "references": [],
                        "stream": self.llm_service.chat_stream(prompt, history_messages),
                        "intent": intent_code,
                        "intent_label": intent_label,
                    }
                answer = await self.llm_service.chat(prompt, history_messages)
                return {
                    "answer": answer,
                    "references": [],
                    "intent": intent_code,
                    "intent_label": intent_label,
                }
            return {
                "answer": "抱歉，我在知识库中没有找到与您问题相关的信息。建议您联系人工客服获取帮助。",
                "references": [],
                "intent": intent_code,
                "intent_label": intent_label,
            }

        # 2. 构建 Prompt
        prompt = build_rag_prompt(query, retrieved_chunks, history_messages)

        # 3. 调用 LLM
        if stream:
            stream_gen = self.llm_service.chat_stream(prompt, history_messages)
            references = format_references_for_response(retrieved_chunks)
            return {
                "answer": None,
                "references": references,
                "stream": stream_gen,
                "intent": intent_code,
                "intent_label": intent_label,
            }
        else:
            answer = await self.llm_service.chat(prompt, history_messages)
            references = format_references_for_response(retrieved_chunks)
            return {
                "answer": answer,
                "references": references,
                "intent": intent_code,
                "intent_label": intent_label,
            }

    async def generate_followups(self, last_answer: str) -> List[str]:
        """
        基于 AI 回答生成 2-3 个追问建议

        Args:
            last_answer: AI 刚刚生成的完整回答

        Returns:
            ["追问问题1", "追问问题2", "追问问题3"]
        """
        import json
        prompt = build_followup_prompt(last_answer[:1500])  # 截断避免超长
        try:
            result = await self.llm_service.chat(prompt, temperature=0.7, max_tokens=200)
            # 提取 JSON 数组
            result = result.strip()
            # 处理可能的 markdown 代码块包裹
            if result.startswith("```"):
                result = result.split("\n", 1)[1]
                result = result.rsplit("\n", 1)[0]
            if result.startswith("json"):
                result = result[4:].strip()
            questions = json.loads(result)
            if isinstance(questions, list) and len(questions) > 0:
                return questions[:3]  # 最多3个
        except Exception as e:
            logger.warning(f"Followup generation failed: {e}")
        return []

    async def _retrieve(self, query: str) -> List[dict]:
        """
        检索步骤：
        1. 将用户问题向量化
        2. 在向量数据库中搜索相似内容
        3. 按相似度排序，过滤低分结果
        4. 返回 Top-K 结果
        """
        # 向量化查询
        if settings.EMBEDDING_PROVIDER == "none":
            return keyword_retrieve(query)

        query_embedding = await self.embedding_service.embed_query(query)

        # 向量检索
        results = vector_store.search(
            query_embedding=query_embedding,
            top_k=settings.RETRIEVAL_TOP_K,
            score_threshold=settings.RETRIEVAL_SCORE_THRESHOLD,
        )

        logger.info(f"Retrieved {len(results)} chunks for query: {query[:50]}...")

        # 按相似度降序排列（Chroma 已排序，这里做二次确认）
        results.sort(key=lambda x: x.get("score", 0), reverse=True)

        return results


# 全局单例
rag_service = RAGService()
