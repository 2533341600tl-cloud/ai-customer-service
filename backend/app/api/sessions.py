"""
API 路由 - 会话管理
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models import User, get_db
from app.schemas import SessionCreate, APIResponse
from app.services.auth_service import get_current_user
from app.services.session_service import (
    create_session, get_user_sessions, get_session_messages,
)

router = APIRouter(prefix="/api/sessions", tags=["会话"])


@router.post("", response_model=APIResponse)
async def new_session(
    req: SessionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建新会话"""
    session = create_session(user.id, req.title, db)
    return APIResponse(
        code=0,
        message="会话创建成功",
        data={"session_id": session.id, "title": session.title},
    )


@router.get("", response_model=APIResponse)
async def list_sessions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取会话列表"""
    sessions = get_user_sessions(user.id, db)
    return APIResponse(
        code=0,
        data={"sessions": sessions, "total": len(sessions)},
    )


@router.get("/{session_id}", response_model=APIResponse)
async def get_session_detail(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取会话消息列表"""
    try:
        data = get_session_messages(session_id, user.id, db)
        return APIResponse(code=0, data=data)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{session_id}", response_model=APIResponse)
async def delete_session(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除会话（软删除）"""
    from app.models import Session
    session = db.query(Session).filter(
        Session.id == session_id,
        Session.user_id == user.id,
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    session.is_active = False
    db.commit()

    return APIResponse(code=0, message="会话已删除")
