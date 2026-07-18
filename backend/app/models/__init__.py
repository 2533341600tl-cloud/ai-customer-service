"""
数据库模型定义 - SQLAlchemy ORM
"""
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean,
    ForeignKey, Float, JSON, Enum, BigInteger,
    create_engine
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.sql import func
from app.config import settings
import enum

Base = declarative_base()

# ========== 枚举 ==========

class DocStatus(str, enum.Enum):
    PENDING = "pending"     # 待处理
    PROCESSING = "processing"  # 处理中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"       # 失败

class FeedbackType(str, enum.Enum):
    LIKE = "like"
    DISLIKE = "dislike"

class IntentType(str, enum.Enum):
    PRODUCT_INQUIRY = "product_inquiry"   # 产品咨询
    AFTER_SALES = "after_sales"           # 售后服务
    COMPLAINT = "complaint"               # 投诉
    OTHER = "other"                       # 其他

# ========== 用户表 ==========

class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    phone = Column(String(20), unique=True, nullable=True, index=True)
    email = Column(String(100), unique=True, nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)
    nickname = Column(String(50), default="用户")
    avatar_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    sessions = relationship("Session", back_populates="user", lazy="dynamic")

# ========== 会话表 ==========

class Session(Base):
    __tablename__ = "sessions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(100), default="新对话")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 关系
    user = relationship("User", back_populates="sessions")
    messages = relationship("Message", back_populates="session", lazy="dynamic", order_by="Message.created_at")

# ========== 消息表 ==========

class Message(Base):
    __tablename__ = "messages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    session_id = Column(BigInteger, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user" / "assistant"
    content = Column(Text, nullable=False)
    intent = Column(String(30), nullable=True)  # 意图分类（可选扩展）
    # 引用知识源（JSON格式）
    # [{"doc_name": "产品介绍.txt", "chunk_summary": "..."}]
    references = Column(JSON, nullable=True)
    # 反馈
    feedback = Column(String(20), nullable=True)  # like / dislike
    feedback_text = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    # 关系
    session = relationship("Session", back_populates="messages")

# ========== 知识文档表 ==========

class KnowledgeDoc(Base):
    """知识库文档元数据"""
    __tablename__ = "knowledge_docs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # txt / md / pdf
    file_size = Column(Integer, nullable=False)
    chunk_count = Column(Integer, default=0)
    status = Column(String(20), default=DocStatus.PENDING.value)
    error_msg = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

# ========== 用户每日查询计数 ==========

class DailyQueryCount(Base):
    """用户每日查询次数追踪"""
    __tablename__ = "daily_query_counts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    query_date = Column(String(10), nullable=False)  # YYYY-MM-DD
    count = Column(Integer, default=0)

# ========== 数据库引擎初始化 ==========

engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """获取数据库会话（依赖注入用）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """初始化数据库表"""
    Base.metadata.create_all(bind=engine)
