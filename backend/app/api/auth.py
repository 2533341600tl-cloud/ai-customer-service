"""
API 路由 - 用户认证
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.models import User, get_db
from app.schemas import UserRegister, UserLogin, TokenResponse, UserInfo, APIResponse
from app.services.auth_service import (
    hash_password, verify_password,
    create_access_token, get_current_user,
)

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register", response_model=APIResponse)
async def register(req: UserRegister, db: Session = Depends(get_db)):
    """
    用户注册
    支持手机号+密码 或 邮箱+密码两种方式（至少提供一个）
    """
    # 校验：手机号或邮箱至少填一个
    if not req.phone and not req.email:
        raise HTTPException(status_code=400, detail="手机号和邮箱至少填写一项")

    # 检查账号是否已存在
    if req.phone:
        exist = db.query(User).filter(User.phone == req.phone).first()
        if exist:
            raise HTTPException(status_code=400, detail="该手机号已被注册")
    if req.email:
        exist = db.query(User).filter(User.email == req.email).first()
        if exist:
            raise HTTPException(status_code=400, detail="该邮箱已被注册")

    # 创建用户
    user = User(
        phone=req.phone,
        email=req.email,
        password_hash=hash_password(req.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 生成令牌
    token = create_access_token(user.id)

    return APIResponse(
        code=0,
        message="注册成功",
        data={
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "phone": user.phone,
                "email": user.email,
                "nickname": user.nickname,
                "avatar_url": user.avatar_url,
            },
        },
    )


@router.post("/login", response_model=APIResponse)
async def login(req: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录
    支持手机号或邮箱作为账号
    """
    # 查找用户
    user = db.query(User).filter(
        (User.phone == req.account) | (User.email == req.account)
    ).first()

    if not user:
        raise HTTPException(status_code=401, detail="账号或密码错误")

    if not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="账户已被禁用")

    # 生成令牌
    token = create_access_token(user.id)

    return APIResponse(
        code=0,
        message="登录成功",
        data={
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user.id,
                "phone": user.phone,
                "email": user.email,
                "nickname": user.nickname,
                "avatar_url": user.avatar_url,
            },
        },
    )


@router.get("/me", response_model=APIResponse)
async def get_me(user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return APIResponse(
        code=0,
        data={
            "id": user.id,
            "phone": user.phone,
            "email": user.email,
            "nickname": user.nickname,
            "avatar_url": user.avatar_url,
        },
    )
