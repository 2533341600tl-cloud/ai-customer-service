"""
Pydantic 请求/响应模型
"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime


# ========== 用户认证 ==========

class UserRegister(BaseModel):
    phone: Optional[str] = Field(None, pattern=r"^1[3-9]\d{9}$", description="手机号")
    email: Optional[EmailStr] = None
    password: str = Field(..., min_length=6, max_length=50)
    code: Optional[str] = Field(None, description="验证码（手机注册时使用）")

class UserLogin(BaseModel):
    account: str = Field(..., description="手机号或邮箱")
    password: str = Field(..., min_length=6)

class UserInfo(BaseModel):
    id: int
    phone: Optional[str]
    email: Optional[str]
    nickname: str
    avatar_url: Optional[str]

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserInfo

# ========== 会话管理 ==========

class SessionCreate(BaseModel):
    title: str = Field("新对话", max_length=100)

class SessionInfo(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    last_message: Optional[str] = None

class SessionList(BaseModel):
    sessions: List[SessionInfo]
    total: int

# ========== 消息 ==========

class ChatRequest(BaseModel):
    session_id: int
    content: str = Field(..., min_length=1, max_length=500)
    use_history: bool = True

class MessageInfo(BaseModel):
    id: int
    role: str
    content: str
    intent: Optional[str] = None
    references: Optional[List[dict]] = None
    feedback: Optional[str] = None
    feedback_text: Optional[str] = None
    created_at: datetime

class ChatResponse(BaseModel):
    message_id: int
    answer: str
    references: List[dict] = []
    intent: Optional[str] = None

class MessageList(BaseModel):
    messages: List[MessageInfo]
    session_id: int
    session_title: str

# ========== 反馈 ==========

class FeedbackSubmit(BaseModel):
    message_id: int
    feedback: str = Field(..., pattern="^(like|dislike)$")
    feedback_text: Optional[str] = Field(None, max_length=500)

# ========== 知识库 ==========

class KnowledgeDocInfo(BaseModel):
    id: int
    original_filename: str
    file_type: str
    file_size: int
    chunk_count: int
    status: str
    error_msg: Optional[str] = None
    created_at: datetime

class KnowledgeDocList(BaseModel):
    docs: List[KnowledgeDocInfo]
    total: int

# ========== 通用响应 ==========

class APIResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: Optional[dict] = None
