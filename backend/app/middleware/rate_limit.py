"""
限流中间件
基于内存的简单限流（生产环境建议使用 Redis）
"""
import time
from collections import defaultdict
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from app.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    基于滑动窗口的简易限流
    默认：每个用户每天 100 次查询
    此中间件作为第一层防御，精确限制在业务层实现
    """

    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(list)  # {user_id: [timestamp, ...]}

    async def dispatch(self, request: Request, call_next):
        # 仅对聊天接口限流
        if "/api/chat/send" in request.url.path:
            user_id = self._get_user_id(request)
            if user_id:
                now = time.time()
                window_start = now - self.window_seconds

                # 清理过期记录
                self.requests[user_id] = [
                    t for t in self.requests[user_id] if t > window_start
                ]

                if len(self.requests[user_id]) >= self.max_requests:
                    raise HTTPException(
                        status_code=429,
                        detail="请求过于频繁，请稍后再试",
                    )

                self.requests[user_id].append(now)

        response = await call_next(request)
        return response

    def _get_user_id(self, request: Request) -> str:
        """从请求中提取用户标识"""
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:]
            from app.services.auth_service import decode_access_token
            user_id = decode_access_token(token)
            return str(user_id) if user_id else request.client.host
        return request.client.host
