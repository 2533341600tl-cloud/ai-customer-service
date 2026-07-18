"""
AI智能客服系统 - FastAPI 主入口
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings, BASE_DIR
from app.api import (
    auth_router,
    sessions_router,
    chat_router,
    knowledge_router,
    admin_router,
)
from app.middleware import RateLimitMiddleware
from app.models import init_db, SessionLocal, User, KnowledgeDoc, DocStatus

# 日志配置
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def _init_sample_knowledge():
    """
    首次启动时自动向量化 data/ 目录下的示例文档。
    - 仅在知识库为空时执行（避免重复初始化）
    - 创建系统用户用于关联示例文档
    """
    data_dir = Path(BASE_DIR) / "data"
    if not data_dir.exists():
        return

    sample_files = sorted(data_dir.glob("*"))
    file_list = [f for f in sample_files if f.suffix.lower() in (".txt", ".md", ".pdf")]
    if not file_list:
        return

    db = SessionLocal()
    try:
        # 检查是否已有知识文档（已初始化过则跳过）
        existing_count = db.query(KnowledgeDoc).count()
        if existing_count > 0:
            logger.info(f"Knowledge base already has {existing_count} docs, skipping auto-init")
            return

        # 创建或获取系统用户
        system_user = db.query(User).filter(User.email == "system@local").first()
        if not system_user:
            system_user = User(
                email="system@local",
                phone=None,
                password_hash="system",  # 系统用户不可登录
                nickname="系统",
            )
            db.add(system_user)
            db.commit()
            db.refresh(system_user)
            logger.info("Created system user for sample documents")

        from app.core.document_parser import parse_document, chunk_text
        from app.core.embedding import get_embedding
        from app.core.vector_store import vector_store

        embedding_service = get_embedding()

        for file_path in file_list:
            try:
                file_name = file_path.name
                ext = file_path.suffix.lstrip(".").lower()

                # 解析文档
                text = parse_document(str(file_path))
                if not text or len(text.strip()) < 20:
                    logger.warning(f"Skipping {file_name}: content too short")
                    continue

                # 分块
                chunks_with_meta = chunk_text(text)
                if not chunks_with_meta:
                    continue

                chunks = [c[0] for c in chunks_with_meta]
                meta_list = [
                    {
                        "doc_id": "0",  # 临时占位，commit 后更新
                        "doc_name": file_name,
                        "chunk_index": i,
                        "chunk_size": len(c[0]),
                        "file_type": ext,
                    }
                    for i, c in enumerate(chunks_with_meta)
                ]

                # 先创建数据库记录（pending）
                doc = KnowledgeDoc(
                    user_id=system_user.id,
                    filename=file_name,
                    original_filename=file_name,
                    file_type=ext,
                    file_size=file_path.stat().st_size,
                    status=DocStatus.PROCESSING.value,
                )
                db.add(doc)
                db.commit()
                db.refresh(doc)

                # 更新 meta 中的 doc_id
                for m in meta_list:
                    m["doc_id"] = str(doc.id)

                # 向量化
                embeddings = await embedding_service.embed(chunks)

                # 存入向量库
                vector_store.add_documents(
                    doc_id=doc.id,
                    chunks=chunks,
                    embeddings=embeddings,
                    metadata_list=meta_list,
                )

                # 更新状态为完成
                doc.status = DocStatus.COMPLETED.value
                doc.chunk_count = len(chunks)
                db.commit()

                logger.info(f"Auto-initialized sample doc: {file_name} ({len(chunks)} chunks)")

            except Exception as e:
                logger.error(f"Failed to auto-init doc {file_path.name}: {e}")
                # 标记失败
                if 'doc' in locals():
                    doc.status = DocStatus.FAILED.value
                    doc.error_msg = str(e)
                    db.commit()

        final_count = db.query(KnowledgeDoc).count()
        logger.info(f"Sample knowledge initialization complete: {final_count} docs loaded")

    except Exception as e:
        logger.error(f"Sample knowledge initialization failed: {e}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    try:
        init_db()
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        logger.warning("The server will start but database may not be available")

    # 启动时按配置决定是否自动初始化示例知识库
    if settings.AUTO_INIT_SAMPLE_KNOWLEDGE:
        try:
            await _init_sample_knowledge()
        except Exception as e:
            logger.warning(f"Sample knowledge auto-init skipped: {e}")
    else:
        logger.info("Sample knowledge auto-init disabled by configuration")

    yield

    # 关闭时：清理资源
    logger.info(f"Shutting down {settings.APP_NAME}")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于 LLM + RAG 架构的企业级智能客服系统",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

# ========== CORS 跨域配置 ==========
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== 限流中间件 ==========
# app.add_middleware(RateLimitMiddleware, max_requests=20, window_seconds=60)

# ========== 注册路由 ==========
app.include_router(auth_router)
app.include_router(sessions_router)
app.include_router(chat_router)
app.include_router(knowledge_router)
app.include_router(admin_router)


# ========== 全局异常处理 ==========
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": -1,
            "message": f"服务器内部错误: {str(exc)}",
            "data": None,
        },
    )


# ========== 健康检查 ==========
@app.get("/api/health", tags=["系统"])
async def health_check():
    """健康检查接口"""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


@app.get("/api/health/llm", tags=["系统"])
async def llm_health():
    """LLM 服务连通性检查"""
    from app.services.llm_service import LLMService
    try:
        service = LLMService()
        result = await service.chat("你好，请回复'连接正常'")
        return {"status": "ok", "llm_provider": settings.LLM_PROVIDER, "test_result": result[:50]}
    except Exception as e:
        return {"status": "error", "llm_provider": settings.LLM_PROVIDER, "error": str(e)}


# ========== 启动入口 ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=settings.DEBUG,
        log_level="info",
    )
