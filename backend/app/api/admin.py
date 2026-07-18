"""
API 路由 - 后台管理（可选扩展）
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models import User, Session, Message, KnowledgeDoc, DailyQueryCount, get_db
from app.schemas import APIResponse
from app.services.auth_service import get_current_user
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/admin", tags=["管理后台"])


@router.get("/dashboard", response_model=APIResponse)
async def admin_dashboard(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    管理后台仪表盘数据
    包含：用户数、会话数、消息数、知识文档数、问答趋势
    """
    # 基础统计
    total_users = db.query(func.count(User.id)).scalar()
    total_sessions = db.query(func.count(Session.id)).filter(Session.is_active == True).scalar()
    total_messages = db.query(func.count(Message.id)).scalar()
    total_docs = db.query(func.count(KnowledgeDoc.id)).scalar()

    # 最近7天问答趋势
    today = datetime.now()
    trend = []
    for i in range(7):
        date = today - timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        count = db.query(func.sum(DailyQueryCount.count)).filter(
            DailyQueryCount.query_date == date_str
        ).scalar() or 0
        trend.append({"date": date_str, "count": count})
    trend.reverse()

    # 今日统计
    today_str = today.strftime("%Y-%m-%d")
    today_queries = db.query(func.sum(DailyQueryCount.count)).filter(
        DailyQueryCount.query_date == today_str
    ).scalar() or 0

    # 反馈统计
    total_ai_msgs = db.query(func.count(Message.id)).filter(
        Message.role == "assistant"
    ).scalar() or 0
    like_count = db.query(func.count(Message.id)).filter(
        Message.role == "assistant",
        Message.feedback == "like",
    ).scalar() or 0
    dislike_count = db.query(func.count(Message.id)).filter(
        Message.role == "assistant",
        Message.feedback == "dislike",
    ).scalar() or 0
    feedback_rate = round((like_count + dislike_count) / max(total_ai_msgs, 1) * 100, 1)
    like_ratio = round(like_count / max(like_count + dislike_count, 1) * 100, 1)

    return APIResponse(
        code=0,
        data={
            "overview": {
                "total_users": total_users,
                "total_sessions": total_sessions,
                "total_messages": total_messages,
                "total_documents": total_docs,
                "today_queries": today_queries,
            },
            "feedback": {
                "total_ai_messages": total_ai_msgs,
                "like_count": like_count,
                "dislike_count": dislike_count,
                "feedback_rate": feedback_rate,
                "like_ratio": like_ratio,
            },
            "daily_trend": trend,
        },
    )


@router.get("/sessions", response_model=APIResponse)
async def admin_sessions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    page: int = 1,
    page_size: int = 20,
):
    """查看全部会话记录"""
    offset = (page - 1) * page_size
    sessions = db.query(Session).order_by(
        Session.updated_at.desc()
    ).offset(offset).limit(page_size).all()

    total = db.query(func.count(Session.id)).scalar()

    return APIResponse(
        code=0,
        data={
            "sessions": [
                {
                    "id": s.id,
                    "user_id": s.user_id,
                    "title": s.title,
                    "created_at": s.created_at.isoformat() if s.created_at else None,
                    "updated_at": s.updated_at.isoformat() if s.updated_at else None,
                }
                for s in sessions
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        },
    )
