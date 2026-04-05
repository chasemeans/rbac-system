"""Course router — browse, purchase, my courses (user-facing)."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from middleware.auth import get_current_user
from models.user import User
from schemas.course import CourseOut, UserCourseOut
from services.course_service import list_all_courses, purchase_course, get_user_courses

router = APIRouter(prefix="/api/courses", tags=["课程"])


@router.get("", response_model=List[CourseOut], summary="浏览可购买课程")
async def browse_courses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    courses = list_all_courses(db)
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


@router.post("/{course_id}/purchase", response_model=UserCourseOut, summary="购买课程")
async def purchase(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enrollment = purchase_course(db, current_user.id, course_id)
    from models.course import Course
    from config import now_cn
    course = db.query(Course).filter(Course.id == course_id).first()
    now = now_cn()
    return UserCourseOut(
        id=enrollment.id,
        course_id=enrollment.course_id,
        course_title=course.title if course else None,
        course_type=course.type if course else None,
        purchased_at=enrollment.purchased_at,
        expires_at=enrollment.expires_at,
        is_expired=enrollment.expires_at < now,
    )


@router.get("/my", response_model=List[UserCourseOut], summary="我的课程")
async def my_courses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_user_courses(db, current_user.id)
