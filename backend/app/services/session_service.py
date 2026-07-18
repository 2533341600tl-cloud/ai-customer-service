"""
会话管理服务
"""
import logging
import re
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.config import settings
from app.models import Session, Message, User, FeedbackType

logger = logging.getLogger(__name__)


def _is_placeholder_title(title: str) -> bool:
    """判断会话标题是否还是默认值或明显乱码"""
    if not title:
        return True

    stripped = title.strip()
    if stripped in ("新对话", "对话"):
        return True

    question_count = stripped.count("?")
    return question_count > 0 and question_count >= max(3, len(stripped) // 2)


def _build_session_title(content: str, max_length: int = 18) -> str:
    """根据用户首条消息生成简短会话标题"""
    title = re.sub(r"\s+", " ", content).strip()
    title = title.strip("，。！？,.!?；;：:")
    if not title:
        return "新对话"
    if len(title) > max_length:
        return f"{title[:max_length]}..."
    return title


def create_session(user_id: int, title: str, db: Session) -> Session:
    """创建新会话"""
    session = Session(
        user_id=user_id,
        title=title or "新对话",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_user_sessions(user_id: int, db: Session) -> List[dict]:
    """获取用户的所有会话列表"""
    sessions = db.query(Session).filter(
        Session.user_id == user_id,
        Session.is_active == True,
    ).order_by(Session.updated_at.desc()).all()

    result = []
    for s in sessions:
        # 获取最后一条消息预览
        last_msg = db.query(Message).filter(
            Message.session_id == s.id
        ).order_by(Message.created_at.desc()).first()

        msg_count = db.query(func.count(Message.id)).filter(
            Message.session_id == s.id
        ).scalar()

        result.append({
            "id": s.id,
            "title": s.title,
            "created_at": s.created_at,
            "updated_at": s.updated_at,
            "message_count": msg_count or 0,
            "last_message": last_msg.content[:50] if last_msg else None,
        })

    return result


def get_session_messages(session_id: int, user_id: int, db: Session) -> dict:
    """获取会话的所有消息"""
    session = db.query(Session).filter(
        Session.id == session_id,
        Session.user_id == user_id,
    ).first()

    if not session:
        raise ValueError("会话不存在或无权访问")

    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at.asc()).all()

    return {
        "session_id": session.id,
        "session_title": session.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "intent": m.intent,
                "references": m.references,
                "feedback": m.feedback,
                "feedback_text": m.feedback_text,
                "created_at": m.created_at,
            }
            for m in messages
        ],
    }


def get_history_messages(session_id: int, limit: int = 10) -> List[dict]:
    """获取最近的 N 条历史消息（用于构建上下文）"""
    from app.models import get_db
    db = next(get_db())

    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at.desc()).limit(limit).all()

    return [
        {"role": m.role, "content": m.content}
        for m in reversed(messages)  # 按时间正序返回
    ]


def save_message(
    session_id: int,
    role: str,
    content: str,
    intent: Optional[str] = None,
    references: Optional[list] = None,
    db: Session = None,
) -> Message:
    """保存消息到数据库"""
    close_db = False
    if db is None:
        from app.models import SessionLocal
        db = SessionLocal()
        close_db = True

    try:
        message = Message(
            session_id=session_id,
            role=role,
            content=content,
            intent=intent,
            references=references,
        )
        db.add(message)

        # 更新会话时间；如果标题仍是默认值或乱码，则用用户消息自动命名
        session_updates = {"updated_at": datetime.now()}
        if role == "user":
            session = db.query(Session).filter(Session.id == session_id).first()
            if session and _is_placeholder_title(session.title):
                session_updates["title"] = _build_session_title(content)

        db.query(Session).filter(Session.id == session_id).update(session_updates)

        db.commit()
        db.refresh(message)
        return message
    finally:
        if close_db:
            db.close()


def submit_feedback(
    message_id: int,
    user_id: int,
    feedback: str,
    feedback_text: Optional[str] = None,
    db: Session = None,
) -> bool:
    """提交消息反馈（校验消息是否属于当前用户）"""
    msg = (
        db.query(Message)
        .join(Session, Message.session_id == Session.id)
        .filter(Message.id == message_id, Session.user_id == user_id)
        .first()
    )
    if not msg:
        raise ValueError("消息不存在或无权操作")

    msg.feedback = feedback
    msg.feedback_text = feedback_text
    db.commit()
    return True


def check_daily_limit(user_id: int, db: Session) -> tuple:
    """检查用户每日查询次数限制"""
    from app.models import DailyQueryCount

    today = datetime.now().strftime("%Y-%m-%d")
    record = db.query(DailyQueryCount).filter(
        DailyQueryCount.user_id == user_id,
        DailyQueryCount.query_date == today,
    ).first()

    if record is None:
        record = DailyQueryCount(user_id=user_id, query_date=today, count=0)
        db.add(record)
        db.commit()

    return record.count < settings.DAILY_QUERY_LIMIT, record.count


def increment_daily_count(user_id: int, db: Session):
    """增加用户每日查询计数"""
    from app.models import DailyQueryCount

    today = datetime.now().strftime("%Y-%m-%d")
    record = db.query(DailyQueryCount).filter(
        DailyQueryCount.user_id == user_id,
        DailyQueryCount.query_date == today,
    ).first()

    if record:
        record.count += 1
    else:
        record = DailyQueryCount(user_id=user_id, query_date=today, count=1)
        db.add(record)

    db.commit()
