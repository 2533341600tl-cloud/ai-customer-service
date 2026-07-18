"""
向量数据库服务
基于 Chroma 实现向量存储与检索
"""
import logging
from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """向量数据库管理，封装 Chroma 操作"""

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )

    def _get_collection(self, collection_name: str = "knowledge_base"):
        """获取或创建集合"""
        return self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}  # 使用余弦相似度
        )

    def add_documents(
        self,
        doc_id: int,
        chunks: List[str],
        embeddings: List[List[float]],
        metadata_list: List[dict],
        collection_name: str = "knowledge_base",
    ):
        """向向量库中添加文档分块"""
        collection = self._get_collection(collection_name)
        ids = [f"doc_{doc_id}_chunk_{i}" for i in range(len(chunks))]

        # 分批插入，避免一次插入过多
        batch_size = 100
        for i in range(0, len(ids), batch_size):
            collection.add(
                ids=ids[i:i+batch_size],
                embeddings=embeddings[i:i+batch_size],
                documents=chunks[i:i+batch_size],
                metadatas=metadata_list[i:i+batch_size],
            )

        logger.info(f"Added {len(chunks)} chunks for doc_id={doc_id}")

    def search(
        self,
        query_embedding: List[float],
        top_k: int = None,
        score_threshold: float = None,
        collection_name: str = "knowledge_base",
    ) -> List[dict]:
        """
        向量检索：返回相似的文档分块
        返回格式: [{"content": str, "score": float, "metadata": dict}, ...]
        """
        if top_k is None:
            top_k = settings.RETRIEVAL_TOP_K
        if score_threshold is None:
            score_threshold = settings.RETRIEVAL_SCORE_THRESHOLD

        collection = self._get_collection(collection_name)
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
        )

        formatted = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                distance = results["distances"][0][i] if results["distances"] else 0
                # Chroma cosine 距离转相似度: similarity = 1 - distance
                similarity = 1 - distance if distance else 1.0

                if similarity >= score_threshold:
                    metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                    formatted.append({
                        "content": doc,
                        "score": round(similarity, 4),
                        "metadata": metadata,
                    })

        return formatted

    def delete_document(self, doc_id: int, collection_name: str = "knowledge_base"):
        """删除指定文档的所有向量"""
        collection = self._get_collection(collection_name)
        # Chroma 按 metadata 过滤删除
        collection.delete(where={"doc_id": str(doc_id)})
        logger.info(f"Deleted vectors for doc_id={doc_id}")

    def get_collection_stats(self, collection_name: str = "knowledge_base") -> dict:
        """获取集合统计信息"""
        collection = self._get_collection(collection_name)
        return {
            "name": collection.name,
            "count": collection.count(),
        }


# 全局单例
vector_store = VectorStore()
