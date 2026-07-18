"""
Embedding 向量化服务
支持 OpenAI Embedding API 和本地模型
"""
from abc import ABC, abstractmethod
from typing import List
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class BaseEmbedding(ABC):
    """Embedding 抽象基类"""

    @abstractmethod
    async def embed(self, texts: List[str]) -> List[List[float]]:
        """将文本列表转换为向量列表"""
        pass

    @abstractmethod
    async def embed_query(self, text: str) -> List[float]:
        """将单条查询文本转换为向量"""
        pass


class OpenAIEmbedding(BaseEmbedding):
    """基于 OpenAI API 的 Embedding"""

    def __init__(self):
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_API_BASE,
        )
        self.model = settings.EMBEDDING_MODEL

    async def embed(self, texts: List[str]) -> List[List[float]]:
        try:
            resp = await self.client.embeddings.create(
                model=self.model,
                input=texts,
            )
            return [item.embedding for item in resp.data]
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            raise

    async def embed_query(self, text: str) -> List[float]:
        embeddings = await self.embed([text])
        return embeddings[0]


class QwenEmbedding(BaseEmbedding):
    """通义千问 Embedding（DashScope）"""

    def __init__(self):
        import httpx
        self.http_client = httpx.AsyncClient(timeout=30)
        self.api_key = settings.DASHSCOPE_API_KEY
        self.model = "text-embedding-v1"

    async def embed(self, texts: List[str]) -> List[List[float]]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        # 通义千问embedding暂不支持batch，逐个调用
        result = []
        for text in texts:
            resp = await self.http_client.post(
                "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding",
                headers=headers,
                json={"model": self.model, "input": {"texts": [text]}},
            )
            data = resp.json()
            result.append(data["output"]["embeddings"][0]["embedding"])
        return result

    async def embed_query(self, text: str) -> List[float]:
        embeddings = await self.embed([text])
        return embeddings[0]


class LocalEmbedding(BaseEmbedding):
    """本地 Embedding 模型（如 bge-m3）"""

    def __init__(self):
        self.model = None  # 延迟加载

    def _lazy_load(self):
        if self.model is None:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading local embedding model: {settings.EMBEDDING_MODEL}")
            self.model = SentenceTransformer(settings.EMBEDDING_MODEL)

    async def embed(self, texts: List[str]) -> List[List[float]]:
        self._lazy_load()
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    async def embed_query(self, text: str) -> List[float]:
        embeddings = await self.embed([text])
        return embeddings[0]


class DisabledEmbedding(BaseEmbedding):
    """禁用向量化时使用的占位实现，用于本地纯 LLM 对话兜底"""

    async def embed(self, texts: List[str]) -> List[List[float]]:
        raise RuntimeError("Embedding 已禁用，无法执行知识库向量检索")

    async def embed_query(self, text: str) -> List[float]:
        raise RuntimeError("Embedding 已禁用，无法执行知识库向量检索")


def get_embedding() -> BaseEmbedding:
    """工厂函数：根据配置创建 Embedding 实例"""
    if settings.EMBEDDING_PROVIDER == "openai":
        return OpenAIEmbedding()
    elif settings.EMBEDDING_PROVIDER == "qwen":
        return QwenEmbedding()
    elif settings.EMBEDDING_PROVIDER == "local":
        return LocalEmbedding()
    elif settings.EMBEDDING_PROVIDER == "none":
        return DisabledEmbedding()
    else:
        raise ValueError(f"Unknown embedding provider: {settings.EMBEDDING_PROVIDER}")
