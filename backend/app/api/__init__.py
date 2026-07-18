"""
API 路由汇总
"""
from app.api.auth import router as auth_router
from app.api.sessions import router as sessions_router
from app.api.chat import router as chat_router
from app.api.knowledge import router as knowledge_router
from app.api.admin import router as admin_router
