"""
本地关键词检索兜底
用于没有可用 Embedding 服务时，从 backend/data 示例知识库中检索相关片段。
"""
import logging
import re
from pathlib import Path
from typing import List, Set

from app.config import BASE_DIR, settings
from app.core.document_parser import parse_document, chunk_text

logger = logging.getLogger(__name__)

SUPPORTED_EXTS = {".txt", ".md", ".pdf"}


def keyword_retrieve(query: str, top_k: int = None) -> List[dict]:
    """按关键词从本地示例知识库检索相关分块"""
    if top_k is None:
        top_k = settings.RETRIEVAL_TOP_K

    terms = _extract_terms(query)
    if not terms:
        return []

    data_dir = Path(BASE_DIR) / "data"
    if not data_dir.exists():
        logger.warning("Local data directory does not exist: %s", data_dir)
        return []

    results = []
    for file_path in sorted(data_dir.iterdir()):
        if file_path.suffix.lower() not in SUPPORTED_EXTS:
            continue

        try:
            text = parse_document(str(file_path))
            chunks = chunk_text(text)
        except Exception as e:
            logger.warning("Failed to parse local knowledge file %s: %s", file_path.name, e)
            continue

        for index, (content, _meta) in enumerate(chunks):
            score = _score_chunk(query, terms, file_path.name, content)
            if score <= 0:
                continue
            results.append({
                "content": content,
                "score": score,
                "metadata": {
                    "doc_id": f"local-{file_path.stem}",
                    "doc_name": file_path.name,
                    "chunk_index": index,
                    "file_type": file_path.suffix.lstrip("."),
                },
            })

    results.sort(key=lambda item: item["score"], reverse=True)
    limited = results[:top_k]

    for item in limited:
        item["score"] = round(min(item["score"] / 10, 1.0), 4)

    logger.info("Keyword retrieved %s chunks for query: %s", len(limited), query[:50])
    return limited


def _extract_terms(query: str) -> Set[str]:
    """提取中文词片段和英文/数字关键词"""
    normalized = query.lower().strip()
    terms: Set[str] = set()

    for token in re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", normalized):
        if not token:
            continue
        if re.fullmatch(r"[\u4e00-\u9fff]+", token):
            terms.add(token)
            for size in (2, 3, 4):
                if len(token) >= size:
                    for i in range(len(token) - size + 1):
                        terms.add(token[i:i + size])
        else:
            terms.add(token)

    # 常见售后问法补充，提升短问题命中率
    if "退" in query or "换" in query:
        terms.update({"退货", "换货", "退换货", "退款", "寄回", "审核"})
    if "售后" in query:
        terms.update({"售后", "退货", "换货", "发票", "物流", "客服"})
    if "流程" in query or "步骤" in query:
        terms.update({"流程", "步骤", "申请", "填写", "审核"})

    return {term for term in terms if len(term) >= 2}


def _score_chunk(query: str, terms: Set[str], doc_name: str, content: str) -> float:
    """计算分块与问题的粗略相关度"""
    normalized_doc = doc_name.lower()
    normalized_content = content.lower()
    score = 0.0

    for term in terms:
        weight = 1.0
        if len(term) >= 4:
            weight = 2.0
        elif len(term) == 3:
            weight = 1.5

        content_hits = normalized_content.count(term)
        doc_hits = normalized_doc.count(term)
        score += content_hits * weight
        score += doc_hits * weight * 2

    if query in content:
        score += 5
    if "退货" in query and ("退货流程" in content or "退换货流程" in content):
        score += 6
    if "售后" in query and "售后服务" in content:
        score += 4

    return score
