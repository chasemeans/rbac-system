"""Permission service — RBAC helpers."""

from sqlalchemy.orm import Session
from models.permission import Permission, RolePermission


def get_role_permissions(db: Session, role_id: int) -> list:
    """Get all permission codes for a role."""
    perms = (
        db.query(Permission.code)
        .join(RolePermission)
        .filter(RolePermission.role_id == role_id)
        .all()
    )
    return [p[0] for p in perms]


def check_permission(db: Session, role_id: int, permission_code: str) -> bool:
    """Check if a role has the specified permission."""
    result = (
        db.query(RolePermission)
        .join(Permission)
        .filter(
            RolePermission.role_id == role_id,
            Permission.code == permission_code,
        )
        .first()
    )
    return result is not None
