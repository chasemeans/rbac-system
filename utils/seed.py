"""Seed data: populate initial roles, permissions, admin user, sample data."""

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from models.user import Role, User
from models.permission import Permission, RolePermission
from models.course import Course, UserCourse
from models.point import PointTask
from models.feature import Feature
from utils.security import hash_password
from config import DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD, now_cn


def seed_all(db: Session):
    """Run all seed functions if DB is empty."""
    if db.query(Role).count() == 0:
        seed_roles(db)
    if db.query(Permission).count() == 0:
        seed_permissions(db)
    if db.query(User).count() == 0:
        seed_users(db)
    if db.query(PointTask).count() == 0:
        seed_point_tasks(db)
    if db.query(Feature).count() == 0:
        seed_features(db)
    if db.query(Course).count() == 0:
        seed_courses(db)


def seed_roles(db: Session):
    roles = [
        Role(name="admin", description="超级管理员，拥有所有权限"),
        Role(name="vlogger", description="大V，可创建和管理课程"),
        Role(name="user", description="普通用户，可购买课程和赚取积分"),
    ]
    db.add_all(roles)
    db.commit()


def seed_permissions(db: Session):
    perms = [
        Permission(code="user:list", name="查看用户列表", description="查看系统所有用户"),
        Permission(code="user:edit_role", name="修改用户角色", description="修改任意用户的角色"),
        Permission(code="user:view_all", name="查看所有用户数据", description="查看所有用户详细信息"),
        Permission(code="course:create", name="创建课程", description="创建新课程"),
        Permission(code="course:edit_own", name="编辑自己的课程", description="编辑自己创建的课程"),
        Permission(code="course:view_all", name="查看所有课程", description="查看系统所有课程"),
        Permission(code="course:view_own", name="查看自己的课程", description="查看自己的课程"),
        Permission(code="course:manage_students", name="管理学员", description="管理自己课程的学员"),
        Permission(code="points:earn", name="赚取积分", description="完成任务赚取积分"),
        Permission(code="points:view_own", name="查看积分", description="查看自己的积分"),
        Permission(code="feature:unlock", name="解锁功能", description="使用积分解锁高阶功能"),
    ]
    db.add_all(perms)
    db.commit()

    # Map permissions to roles
    admin_role = db.query(Role).filter(Role.name == "admin").first()
    vlogger_role = db.query(Role).filter(Role.name == "vlogger").first()
    user_role = db.query(Role).filter(Role.name == "user").first()

    perm_map = {p.code: p for p in db.query(Permission).all()}

    role_perm_data = {
        admin_role.id: [
            "user:list", "user:edit_role", "user:view_all",
            "course:create", "course:view_all",
        ],
        vlogger_role.id: [
            "course:create", "course:edit_own", "course:view_own",
            "course:manage_students",
        ],
        user_role.id: [
            "course:view_own", "points:earn", "points:view_own",
            "feature:unlock",
        ],
    }

    for role_id, codes in role_perm_data.items():
        for code in codes:
            db.add(RolePermission(role_id=role_id, permission_id=perm_map[code].id))
    db.commit()


def seed_users(db: Session):
    admin_role = db.query(Role).filter(Role.name == "admin").first()
    vlogger_role = db.query(Role).filter(Role.name == "vlogger").first()
    user_role = db.query(Role).filter(Role.name == "user").first()

    users = [
        User(
            username=DEFAULT_ADMIN_USERNAME,
            password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
            role_id=admin_role.id,
        ),
        User(
            username="vlogger1",
            password_hash=hash_password("123456"),
            role_id=vlogger_role.id,
        ),
        User(
            username="user1",
            password_hash=hash_password("123456"),
            role_id=user_role.id,
            points=50,
        ),
    ]
    db.add_all(users)
    db.commit()


def seed_point_tasks(db: Session):
    tasks = [
        PointTask(name="每日登录", description="每天登录一次获得积分", points=10, task_type="daily_login"),
        PointTask(name="分享课程", description="分享课程到社交媒体", points=20, task_type="share"),
        PointTask(name="发表评论", description="在课程下发表评论", points=5, task_type="comment"),
    ]
    db.add_all(tasks)
    db.commit()


def seed_features(db: Session):
    features = [
        Feature(code="advanced_recommendation", name="高级课程推荐", required_points=100, description="获取个性化高级课程推荐"),
        Feature(code="vip_support", name="专属客服", required_points=200, description="享受1对1专属客服"),
        Feature(code="vip_badge", name="VIP标识", required_points=500, description="获得VIP专属标识"),
    ]
    db.add_all(features)
    db.commit()


def seed_courses(db: Session):
    vlogger = db.query(User).filter(User.username == "vlogger1").first()
    user = db.query(User).filter(User.username == "user1").first()
    if not vlogger or not user:
        return

    now = now_cn()

    # Course 1: active (30 days validity)
    course1 = Course(
        vlogger_id=vlogger.id,
        title="Python 全栈开发实战",
        description="从零到一学习 Python 全栈开发，包括 FastAPI、SQLAlchemy、前端开发等",
        type="online",
        valid_days=30,
    )
    # Course 2: short validity (3 days, to demo expiration soon)
    course2 = Course(
        vlogger_id=vlogger.id,
        title="线下编程工作坊",
        description="为期一天的线下编程工作坊，名额有限",
        type="offline",
        valid_days=3,
    )
    db.add_all([course1, course2])
    db.commit()

    # Enroll user1 in both courses
    enrollment1 = UserCourse(
        user_id=user.id,
        course_id=course1.id,
        purchased_at=now,
        expires_at=now + timedelta(days=course1.valid_days),
    )
    # Enrollment 2: purchased 4 days ago → already expired (valid_days=3)
    enrollment2 = UserCourse(
        user_id=user.id,
        course_id=course2.id,
        purchased_at=now - timedelta(days=4),
        expires_at=now - timedelta(days=1),  # expired yesterday
    )
    db.add_all([enrollment1, enrollment2])
    db.commit()
