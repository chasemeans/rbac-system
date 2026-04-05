"""Admin router — user management, all courses, stats, application review."""

from datetime import datetime, timezone

from config import now_cn
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from database import get_db
from middleware.auth import require_role
from models.user import User, Role
from models.course import Course
from models.application import VloggerApplication
from schemas.user import UserOut, ChangeRoleRequest, ApplicationReviewRequest, ApplicationOut
from schemas.course import CourseOut
from services.course_service import get_all_courses_admin

router = APIRouter(prefix="/api/admin", tags=["管理员"])


@router.get("/users", response_model=List[UserOut], summary="获取所有用户")
async def list_users(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).options(joinedload(User.role)).all()
    return users


@router.put("/users/{user_id}/role", response_model=UserOut, summary="修改用户角色")
async def change_user_role(
    user_id: int,
    req: ChangeRoleRequest,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user_id).first()
    if not user:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")

    role = db.query(Role).filter(Role.id == req.role_id).first()
    if not role:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="角色不存在")

    user.role_id = req.role_id
    db.commit()
    db.refresh(user)
    # Re-load role relationship
    user = db.query(User).options(joinedload(User.role)).filter(User.id == user_id).first()
    return user


@router.get("/courses", response_model=List[CourseOut], summary="查看所有课程")
async def admin_all_courses(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    courses = get_all_courses_admin(db)
    return [
        CourseOut(
            id=c.id,
            vlogger_id=c.vlogger_id,
            vlogger_name=c.vlogger.username if c.vlogger else None,
            title=c.title,
            description=c.description,
            type=c.type,
            valid_days=c.valid_days,
            created_at=c.created_at,
        )
        for c in courses
    ]


@router.get("/stats", summary="系统统计面板")
async def admin_stats(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    total_users = db.query(User).count()
    total_courses = db.query(Course).count()
    role_counts = {}
    for role in db.query(Role).all():
        role_counts[role.name] = db.query(User).filter(User.role_id == role.id).count()
    pending_apps = db.query(VloggerApplication).filter(VloggerApplication.status == "pending").count()
    return {
        "total_users": total_users,
        "total_courses": total_courses,
        "role_counts": role_counts,
        "pending_applications": pending_apps,
    }


# ─── Application Review ───


@router.get("/applications", response_model=List[ApplicationOut], summary="查看待审批申请")
async def list_applications(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    apps = (
        db.query(VloggerApplication)
        .options(joinedload(VloggerApplication.user))
        .order_by(VloggerApplication.created_at.desc())
        .all()
    )
    return [
        ApplicationOut(
            id=a.id,
            user_id=a.user_id,
            username=a.user.username,
            reason=a.reason,
            status=a.status,
            reviewed_by=a.reviewed_by,
            created_at=a.created_at,
            reviewed_at=a.reviewed_at,
        )
        for a in apps
    ]


@router.put("/applications/{app_id}", response_model=ApplicationOut, summary="审批大V申请")
async def review_application(
    app_id: int,
    req: ApplicationReviewRequest,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    from fastapi import HTTPException, status as http_status
    app = db.query(VloggerApplication).filter(VloggerApplication.id == app_id).first()
    if not app:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="申请不存在")
    if app.status != "pending":
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="该申请已处理")

    app.status = req.status
    app.reviewed_by = current_user.id
    app.reviewed_at = now_cn()

    # If approved, upgrade user role to vlogger
    if req.status == "approved":
        vlogger_role = db.query(Role).filter(Role.name == "vlogger").first()
        user = db.query(User).filter(User.id == app.user_id).first()
        user.role_id = vlogger_role.id

    db.commit()
    db.refresh(app)

    applicant = db.query(User).filter(User.id == app.user_id).first()
    return ApplicationOut(
        id=app.id,
        user_id=app.user_id,
        username=applicant.username,
        reason=app.reason,
        status=app.status,
        reviewed_by=app.reviewed_by,
        created_at=app.created_at,
        reviewed_at=app.reviewed_at,
    )


# ─── Role & Permission Management ───


@router.get("/roles", summary="获取所有角色及其权限")
async def list_roles(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    from models.permission import Permission, RolePermission
    roles = db.query(Role).all()
    result = []
    for r in roles:
        perms = (
            db.query(Permission)
            .join(RolePermission)
            .filter(RolePermission.role_id == r.id)
            .all()
        )
        result.append({
            "id": r.id,
            "name": r.name,
            "description": r.description,
            "permissions": [{"id": p.id, "code": p.code, "name": p.name} for p in perms],
        })
    return result


@router.post("/roles", summary="创建新角色")
async def create_role(
    req: dict,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    from fastapi import HTTPException, status as http_status
    name = req.get("name", "").strip()
    description = req.get("description", "").strip()
    if not name or len(name) < 2:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="角色名称至少2个字符")

    existing = db.query(Role).filter(Role.name == name).first()
    if existing:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="角色名称已存在")

    role = Role(name=name, description=description)
    db.add(role)
    db.commit()
    db.refresh(role)
    return {"id": role.id, "name": role.name, "description": role.description, "permissions": []}


@router.delete("/roles/{role_id}", summary="删除角色")
async def delete_role(
    role_id: int,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    from fastapi import HTTPException, status as http_status
    from models.permission import RolePermission
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="角色不存在")
    if role.name in ("admin", "vlogger", "user"):
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="系统内置角色不可删除")

    # Check if any users have this role
    user_count = db.query(User).filter(User.role_id == role_id).count()
    if user_count > 0:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail=f"该角色下有 {user_count} 个用户，无法删除")

    db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()
    db.delete(role)
    db.commit()
    return {"message": "角色已删除"}


@router.get("/permissions", summary="获取所有权限列表")
async def list_permissions(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    from models.permission import Permission
    perms = db.query(Permission).all()
    return [{"id": p.id, "code": p.code, "name": p.name, "description": p.description} for p in perms]


@router.put("/roles/{role_id}/permissions", summary="设置角色权限")
async def update_role_permissions(
    role_id: int,
    req: dict,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    from fastapi import HTTPException, status as http_status
    from models.permission import Permission, RolePermission
    role = db.query(Role).filter(Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="角色不存在")

    permission_ids = req.get("permission_ids", [])

    # Validate all permission IDs exist
    if permission_ids:
        valid_count = db.query(Permission).filter(Permission.id.in_(permission_ids)).count()
        if valid_count != len(permission_ids):
            raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="包含无效的权限ID")

    # Clear existing and set new permissions
    db.query(RolePermission).filter(RolePermission.role_id == role_id).delete()
    for pid in permission_ids:
        db.add(RolePermission(role_id=role_id, permission_id=pid))
    db.commit()

    # Return updated role with permissions
    perms = (
        db.query(Permission)
        .join(RolePermission)
        .filter(RolePermission.role_id == role_id)
        .all()
    )
    return {
        "id": role.id,
        "name": role.name,
        "description": role.description,
        "permissions": [{"id": p.id, "code": p.code, "name": p.name} for p in perms],
    }

