"""Authentication service."""

from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from models.user import User, Role
from utils.security import hash_password, verify_password, create_access_token


def register_user(db: Session, username: str, password: str) -> User:
    """Register a new user with default 'user' role."""
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已存在")

    user_role = db.query(Role).filter(Role.name == "user").first()
    if not user_role:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="系统角色未初始化")

    user = User(
        username=username,
        password_hash=hash_password(password),
        role_id=user_role.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def login_user(db: Session, username: str, password: str) -> str:
    """Authenticate and return a JWT token."""
    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.username == username)
        .first()
    )
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

    token = create_access_token(data={
        "sub": str(user.id),
        "role": user.role.name,
        "username": user.username,
    })
    return token


def get_user_info(db: Session, user_id: int) -> User:
    """Return user with role loaded."""
    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    return user
