"""
AI智能客服系统 - 应用配置中心
基于 pydantic-settings 实现类型安全的环境变量管理
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Literal, Optional

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    """全局配置类，自动从 .env 文件和环境变量中读取"""

    # ========== 应用基础 ==========
    APP_NAME: str = "AI智能客服系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"

    # ========== 数据库 ==========
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "ai_customer_service"

    @property
    def DATABASE_URL(self) -> str:
        """同步数据库连接串（SQLAlchemy）"""
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        """异步数据库连接串"""
        return f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"

    # ========== LLM 配置 ==========
    LLM_PROVIDER: Literal["openai", "qwen", "ollama"] = "openai"
    OPENAI_API_KEY: str = ""
    OPENAI_API_BASE: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    DASHSCOPE_API_KEY: str = ""
    QWEN_MODEL: str = "qwen-turbo"
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2:7b"

    # ========== Embedding ==========
    EMBEDDING_PROVIDER: Literal["openai", "qwen", "local", "none"] = "openai"
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # ========== 向量数据库 ==========
    VECTOR_DB_TYPE: Literal["chroma", "faiss"] = "chroma"
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    AUTO_INIT_SAMPLE_KNOWLEDGE: bool = True

    # ========== 检索参数 ==========
    RETRIEVAL_TOP_K: int = 5
    RETRIEVAL_SCORE_THRESHOLD: float = 0.5
    DIRECT_LLM_FALLBACK: bool = False

    # ========== 业务限制 ==========
    MAX_QUESTION_LENGTH: int = 500
    DAILY_QUERY_LIMIT: int = 100
    MAX_CONTEXT_MESSAGES: int = 10

    # ========== Redis ==========
    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 6379

    # ========== 服务 ==========
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000

    # ========== JWT ==========
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24小时
    ALGORITHM: str = "HS256"

    model_config = {
        "env_file": str(ENV_FILE),
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
