"""Auth router — register, login, me."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from schemas.user import RegisterRequest, LoginRequest, TokenResponse, UserOut
from services.auth_service import register_user, login_user, get_user_info
from middleware.auth import get_current_user
from models.user import User

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/register", response_model=TokenResponse, summary="用户注册")
async def register(req: RegisterRequest, db: Session = Depends(get_db)):
    user = register_user(db, req.username, req.password)
    token = login_user(db, req.username, req.password)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(req: LoginRequest, db: Session = Depends(get_db)):
    token = login_user(db, req.username, req.password)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut, summary="获取当前用户信息")
async def me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from models.permission import Permission, RolePermission
    user = get_user_info(db, current_user.id)

    # Load permission codes for this user's role
    perms = (
        db.query(Permission.code)
        .join(RolePermission)
        .filter(RolePermission.role_id == user.role_id)
        .all()
    )
    perm_codes = [p[0] for p in perms]

    # Build response with permissions
    return UserOut(
        id=user.id,
        username=user.username,
        role=user.role,
        points=user.points,
        permissions=perm_codes,
        created_at=user.created_at,
    )
