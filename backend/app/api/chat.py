"""
API 路由 - AI 对话（核心接口）
支持 SSE 流式输出
"""
import json
import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.models import User, Session as SessionModel, get_db
from app.schemas import ChatRequest, ChatResponse, FeedbackSubmit, APIResponse
from app.services.auth_service import get_current_user
from app.services.rag_service import rag_service
from app.services.session_service import (
    get_session_messages, save_message,
    submit_feedback, check_daily_limit,
    increment_daily_count,
)
from app.core.streaming import StreamingService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["AI对话"])


def _verify_session_owner(session_id: int, user_id: int, db: Session) -> SessionModel:
    """校验会话是否属于当前用户，不属于则抛出 403"""
    session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.is_active == True,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session.user_id != user_id:
        raise HTTPException(status_code=403, detail="无权访问该会话")
    return session


@router.post("/send")
async def chat_send(
    req: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    AI 对话接口（SSE 流式响应）

    请求体：
    {
        "session_id": 1,
        "content": "如何退货？",
        "use_history": true
    }

    响应（SSE 事件流）：
    data: {"type": "references", "data": [...]}
    data: {"type": "token", "content": "您"}
    data: {"type": "token", "content": "好"}
    data: {"type": "done", "message_id": 123}
    data: {"type": "error", "message": "..."}
    """
    # 1. 先校验会话归属（在保存任何数据之前）
    _verify_session_owner(req.session_id, user.id, db)

    # 2. 检查每日查询限制
    can_query, current_count = check_daily_limit(user.id, db)
    if not can_query:
        raise HTTPException(
            status_code=429,
            detail=f"今日查询次数已达上限（{current_count}次），请明天再试",
        )

    # 3. 保存用户消息
    user_msg = save_message(req.session_id, "user", req.content, db=db)
    increment_daily_count(user.id, db)

    # 4. 获取历史对话
    history = []
    if req.use_history:
        session_data = get_session_messages(req.session_id, user.id, db)
        recent_msgs = session_data["messages"][-10:]  # 最近10条
        history = [
            {"role": m["role"], "content": m["content"]}
            for m in recent_msgs
            if m["id"] != user_msg.id  # 排除刚保存的当前消息
        ]

    # 5. 调用 RAG 获取结果（含意图分类）
    rag_result = await rag_service.answer(
        query=req.content,
        history_messages=history,
        stream=True,
        classify_intent=True,
    )

    references = rag_result.get("references", [])
    stream_gen = rag_result.get("stream")
    fallback_answer = rag_result.get("answer")
    intent_code = rag_result.get("intent", "other")
    intent_label = rag_result.get("intent_label", "其他")

    # 回填用户消息的意图
    if intent_code:
        user_msg.intent = intent_code
        db.commit()

    # 6. 构建 SSE 流式响应
    async def event_generator():
        # 先发送引用信息
        if references:
            yield StreamingService.format_sse({
                "type": "references",
                "data": references,
            })

        # 场景A：检索结果为空，使用兜底话术（非流式回答）
        if fallback_answer and not stream_gen:
            yield StreamingService.format_sse({
                "type": "token",
                "content": fallback_answer,
            })
            ai_msg = save_message(
                session_id=req.session_id,
                role="assistant",
                content=fallback_answer,
                intent=intent_code,
                references=references,
                db=db,
            )
            yield StreamingService.format_sse({
                "type": "done",
                "message_id": ai_msg.id,
            })
            return

        # 场景B：正常流式生成
        full_answer = ""
        if stream_gen:
            async for event in stream_gen:
                data = json.loads(event.replace("data: ", "").strip())
                event_type = data.get("type")

                if event_type == "token":
                    full_answer += data["content"]
                    yield event  # 透传 token
                elif event_type == "error":
                    yield StreamingService.format_sse({
                        "type": "error",
                        "message": data.get("message", "AI服务异常"),
                    })
                    return
                elif event_type == "done":
                    # 不转发底层 done，由上层统一发送带 message_id 的 done
                    continue
                else:
                    yield event  # 透传其他类型（如 references）

        # 保存 AI 回答到数据库，发送最终的 done
        if full_answer:
            ai_msg = save_message(
                session_id=req.session_id,
                role="assistant",
                content=full_answer,
                intent=intent_code,
                references=references,
                db=db,
            )
            # 生成追问建议（在 done 之前发送，前端可据此展示推荐问题）
            followups = await rag_service.generate_followups(full_answer)
            if followups:
                yield StreamingService.format_sse({
                    "type": "suggestions",
                    "data": followups,
                })
            yield StreamingService.format_sse({
                "type": "done",
                "message_id": ai_msg.id,
            })

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/feedback", response_model=APIResponse)
async def submit_message_feedback(
    req: FeedbackSubmit,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """提交消息反馈（点赞/踩），校验消息归属"""
    try:
        submit_feedback(req.message_id, user.id, req.feedback, req.feedback_text, db)
        return APIResponse(code=0, message="反馈提交成功")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
