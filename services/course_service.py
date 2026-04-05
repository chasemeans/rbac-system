"""Course service — CRUD + enrollment + data isolation."""

from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from config import now_cn
from models.course import Course, UserCourse
from models.user import User


# ─── Vlogger Operations (data-isolated) ───


def create_course(db: Session, vlogger_id: int, title: str, description: str,
                  course_type: str, valid_days: int) -> Course:
    course = Course(
        vlogger_id=vlogger_id,
        title=title,
        description=description,
        type=course_type,
        valid_days=valid_days,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def get_vlogger_courses(db: Session, vlogger_id: int) -> List[Course]:
    return db.query(Course).filter(Course.vlogger_id == vlogger_id).all()


def update_course(db: Session, vlogger_id: int, course_id: int, **kwargs) -> Course:
    course = db.query(Course).filter(
        Course.id == course_id,
        Course.vlogger_id == vlogger_id,
    ).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="课程不存在或无权操作")
    for key, value in kwargs.items():
        if value is not None:
            setattr(course, key, value)
    db.commit()
    db.refresh(course)
    return course


def delete_course(db: Session, vlogger_id: int, course_id: int):
    course = db.query(Course).filter(
        Course.id == course_id,
        Course.vlogger_id == vlogger_id,
    ).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="课程不存在或无权操作")
    db.delete(course)
    db.commit()


def get_course_students(db: Session, vlogger_id: int, course_id: int) -> list:
    """Get students for a vlogger's course, with expiration status."""
    course = db.query(Course).filter(
        Course.id == course_id,
        Course.vlogger_id == vlogger_id,
    ).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权查看该课程学员")

    enrollments = (
        db.query(UserCourse)
        .options(joinedload(UserCourse.user))
        .filter(UserCourse.course_id == course_id)
        .all()
    )

    now = now_cn()
    results = []
    for e in enrollments:
        results.append({
            "user_id": e.user_id,
            "username": e.user.username,
            "purchased_at": e.purchased_at,
            "expires_at": e.expires_at,
            "is_expired": e.expires_at < now,
        })
    return results


# ─── User Operations ───


def list_all_courses(db: Session) -> List[Course]:
    """List all courses (for users browsing)."""
    return db.query(Course).options(joinedload(Course.vlogger)).all()


def purchase_course(db: Session, user_id: int, course_id: int) -> UserCourse:
    """User purchases a course — allow renewal if previous enrollment expired."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="课程不存在")

    # Only block if there's an active (non-expired) enrollment
    now = now_cn()
    active = db.query(UserCourse).filter(
        UserCourse.user_id == user_id,
        UserCourse.course_id == course_id,
        UserCourse.expires_at > now,
    ).first()
    if active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="课程仍在有效期内，无需重复购买")

    enrollment = UserCourse(
        user_id=user_id,
        course_id=course_id,
        purchased_at=now,
        expires_at=now + timedelta(days=course.valid_days),
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


def get_user_courses(db: Session, user_id: int) -> list:
    """Get user's purchased courses with expiration status (lazy check)."""
    enrollments = (
        db.query(UserCourse)
        .options(joinedload(UserCourse.course).joinedload(Course.vlogger))
        .filter(UserCourse.user_id == user_id)
        .all()
    )

    now = now_cn()
    results = []
    for e in enrollments:
        results.append({
            "id": e.id,
            "course_id": e.course_id,
            "course_title": e.course.title,
            "course_type": e.course.type,
            "vlogger_name": e.course.vlogger.username if e.course.vlogger else None,
            "purchased_at": e.purchased_at,
            "expires_at": e.expires_at,
            "is_expired": e.expires_at < now,
        })
    return results


# ─── Admin Operations ───


def get_all_courses_admin(db: Session) -> List[Course]:
    """Admin: list all courses with vlogger info."""
    return db.query(Course).options(joinedload(Course.vlogger)).all()
