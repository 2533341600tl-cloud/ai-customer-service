"""
API 路由 - 知识库管理
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.models import User, get_db
from app.schemas import APIResponse
from app.services.auth_service import get_current_user
from app.services.knowledge_service import (
    upload_and_process_document,
    delete_knowledge_document,
    get_knowledge_docs,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    上传知识库文档

    支持格式：.txt / .md / .pdf
    上传后自动解析、分块、向量化存储
    """
    # 验证文件大小（限制 20MB）
    content = await file.read()
    max_size = 20 * 1024 * 1024  # 20MB
    if len(content) > max_size:
        raise HTTPException(status_code=400, detail="文件大小不能超过 20MB")

    # 重置文件指针
    await file.seek(0)

    try:
        doc = await upload_and_process_document(file, user.id, db)
        return APIResponse(
            code=0,
            message="文档上传成功，正在处理中",
            data={
                "id": doc.id,
                "filename": doc.original_filename,
                "status": doc.status,
                "chunk_count": doc.chunk_count,
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"文档处理失败：{str(e)}")


@router.get("/docs", response_model=APIResponse)
async def list_documents(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取知识库文档列表"""
    docs = get_knowledge_docs(user.id, db)
    return APIResponse(
        code=0,
        data={
            "docs": [
                {
                    "id": d.id,
                    "original_filename": d.original_filename,
                    "file_type": d.file_type,
                    "file_size": d.file_size,
                    "chunk_count": d.chunk_count,
                    "status": d.status,
                    "error_msg": d.error_msg,
                    "created_at": d.created_at.isoformat() if d.created_at else None,
                }
                for d in docs
            ],
            "total": len(docs),
        },
    )


@router.delete("/docs/{doc_id}", response_model=APIResponse)
async def remove_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除知识库文档（同时删除向量数据）"""
    try:
        delete_knowledge_document(doc_id, user.id, db)
        return APIResponse(code=0, message="文档已删除")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/stats", response_model=APIResponse)
async def knowledge_stats(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取知识库统计信息"""
    from app.models import KnowledgeDoc
    from app.core.vector_store import vector_store

    docs = db.query(KnowledgeDoc).filter(
        KnowledgeDoc.user_id == user.id
    ).all()

    total_docs = len(docs)
    completed = sum(1 for d in docs if d.status == "completed")
    total_chunks = sum(d.chunk_count for d in docs)

    vs_stats = vector_store.get_collection_stats()

    return APIResponse(
        code=0,
        data={
            "total_documents": total_docs,
            "completed_documents": completed,
            "total_chunks": total_chunks,
            "vector_store": vs_stats,
        },
    )
