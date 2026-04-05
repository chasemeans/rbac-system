"""JWT authentication & RBAC authorization dependencies."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models.user import User
from models.permission import RolePermission, Permission
from utils.security import decode_access_token

bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Extract and validate JWT, return the current User with role loaded."""
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效或已过期的Token",
        )
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token中缺少用户信息")

    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.id == int(user_id))
        .first()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    return user


def require_role(*role_names: str):
    """Dependency factory: restrict access to specific roles. Admin always passes."""
    async def _checker(current_user: User = Depends(get_current_user)):
        if current_user.role.name == "admin":
            return current_user  # admin bypass
        if current_user.role.name not in role_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"需要角色: {', '.join(role_names)}",
            )
        return current_user
    return _checker


def require_permission(permission_code: str):
    """Dependency factory: check fine-grained permission via role_permissions table."""
    async def _checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ):
        if current_user.role.name == "admin":
            return current_user  # admin bypass

        has_perm = (
            db.query(RolePermission)
            .join(Permission)
            .filter(
                RolePermission.role_id == current_user.role_id,
                Permission.code == permission_code,
            )
            .first()
        )
        if not has_perm:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"缺少权限: {permission_code}",
            )
        return current_user
    return _checker
