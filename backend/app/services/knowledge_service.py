"""
知识库管理服务
处理文档上传、解析、分块、向量化、存储的完整流程
"""
import os
import logging
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.config import BASE_DIR
from app.models import KnowledgeDoc, DocStatus
from app.core.document_parser import parse_document, chunk_text, estimate_chunk_count
from app.core.embedding import get_embedding
from app.core.vector_store import vector_store

logger = logging.getLogger(__name__)

# 上传文件存储目录
UPLOAD_DIR = Path(BASE_DIR) / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


async def upload_and_process_document(
    file: UploadFile,
    user_id: int,
    db: Session,
) -> KnowledgeDoc:
    """
    上传文档并异步处理：
    1. 保存文件
    2. 创建数据库记录（状态：pending）
    3. 异步解析 + 分块 + 向量化
    4. 更新状态为 completed/failed
    """
    # 验证文件类型
    ext = Path(file.filename).suffix.lower()
    if ext not in (".txt", ".md", ".pdf"):
        raise ValueError(f"不支持的文件类型: {ext}，仅支持 .txt / .md / .pdf")

    # 保存文件
    safe_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = UPLOAD_DIR / safe_filename

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # 创建数据库记录
    doc = KnowledgeDoc(
        user_id=user_id,
        filename=safe_filename,
        original_filename=file.filename,
        file_type=ext.lstrip("."),
        file_size=len(content),
        status=DocStatus.PENDING.value,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 异步处理
    try:
        await _process_document(doc, str(file_path), db)
    except Exception as e:
        logger.error(f"Document processing failed: {e}")
        doc.status = DocStatus.FAILED.value
        doc.error_msg = str(e)
        db.commit()

    return doc


async def _process_document(doc: KnowledgeDoc, file_path: str, db: Session):
    """处理文档：解析 -> 分块 -> 向量化 -> 存储"""
    from app.core.embedding import get_embedding

    # 1. 更新状态为处理中
    doc.status = DocStatus.PROCESSING.value
    db.commit()

    # 2. 解析文档
    text = parse_document(file_path)
    if not text or len(text.strip()) < 10:
        raise ValueError("文档内容为空或太短（少于10个字符）")

    # 3. 文本分块
    chunks_with_meta = chunk_text(text)
    if not chunks_with_meta:
        raise ValueError("文档无法分块")

    chunks = [c[0] for c in chunks_with_meta]
    meta_list = []
    for i, (chunk_text_content, chunk_meta) in enumerate(chunks_with_meta):
        meta_list.append({
            "doc_id": str(doc.id),
            "doc_name": doc.original_filename,
            "chunk_index": i,
            "chunk_size": len(chunk_text_content),
            "file_type": doc.file_type,
        })

    # 4. 向量化
    embedding_service = get_embedding()
    embeddings = await embedding_service.embed(chunks)

    # 5. 存入向量数据库
    vector_store.add_documents(
        doc_id=doc.id,
        chunks=chunks,
        embeddings=embeddings,
        metadata_list=meta_list,
    )

    # 6. 更新状态
    doc.status = DocStatus.COMPLETED.value
    doc.chunk_count = len(chunks)
    db.commit()

    logger.info(f"Document '{doc.original_filename}' processed: {len(chunks)} chunks")


def delete_knowledge_document(doc_id: int, user_id: int, db: Session) -> bool:
    """删除知识文档（同时删除向量数据）"""
    doc = db.query(KnowledgeDoc).filter(
        KnowledgeDoc.id == doc_id,
        KnowledgeDoc.user_id == user_id,
    ).first()

    if not doc:
        raise ValueError("文档不存在或无权操作")

    # 删除向量数据
    try:
        vector_store.delete_document(doc_id)
    except Exception as e:
        logger.warning(f"Failed to delete vectors for doc {doc_id}: {e}")

    # 删除文件
    file_path = UPLOAD_DIR / doc.filename
    if file_path.exists():
        file_path.unlink()

    # 删除数据库记录
    db.delete(doc)
    db.commit()

    return True


def get_knowledge_docs(user_id: int, db: Session) -> list:
    """获取用户的知识文档列表"""
    return db.query(KnowledgeDoc).filter(
        KnowledgeDoc.user_id == user_id
    ).order_by(KnowledgeDoc.created_at.desc()).all()
