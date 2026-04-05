"""Vlogger router — course CRUD + student management (data-isolated)."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from middleware.auth import require_role
from models.user import User
from schemas.course import CourseCreateRequest, CourseUpdateRequest, CourseOut, StudentOut
from services.course_service import (
    create_course, get_vlogger_courses, update_course, delete_course,
    get_course_students,
)

router = APIRouter(prefix="/api/vlogger", tags=["大V"])


@router.post("/courses", response_model=CourseOut, summary="创建课程")
async def vlogger_create_course(
    req: CourseCreateRequest,
    current_user: User = Depends(require_role("vlogger")),
    db: Session = Depends(get_db),
):
    course = create_course(
        db, current_user.id, req.title, req.description, req.type, req.valid_days
    )
    return CourseOut(
        id=course.id,
        vlogger_id=course.vlogger_id,
        vlogger_name=current_user.username,
        title=course.title,
        description=course.description,
        type=course.type,
        valid_days=course.valid_days,
        created_at=course.created_at,
    )


@router.get("/courses", response_model=List[CourseOut], summary="查看自己的课程")
async def vlogger_list_courses(
    current_user: User = Depends(require_role("vlogger")),
    db: Session = Depends(get_db),
):
    courses = get_vlogger_courses(db, current_user.id)
    return [
        CourseOut(
            id=c.id,
            vlogger_id=c.vlogger_id,
            vlogger_name=current_user.username,
            title=c.title,
            description=c.description,
            type=c.type,
            valid_days=c.valid_days,
            created_at=c.created_at,
        )
        for c in courses
    ]


@router.put("/courses/{course_id}", response_model=CourseOut, summary="编辑课程")
async def vlogger_update_course(
    course_id: int,
    req: CourseUpdateRequest,
    current_user: User = Depends(require_role("vlogger")),
    db: Session = Depends(get_db),
):
    course = update_course(
        db, current_user.id, course_id,
        title=req.title, description=req.description,
        type=req.type, valid_days=req.valid_days,
    )
    return CourseOut(
        id=course.id,
        vlogger_id=course.vlogger_id,
        vlogger_name=current_user.username,
        title=course.title,
        description=course.description,
        type=course.type,
        valid_days=course.valid_days,
        created_at=course.created_at,
    )


@router.delete("/courses/{course_id}", summary="删除课程")
async def vlogger_delete_course(
    course_id: int,
    current_user: User = Depends(require_role("vlogger")),
    db: Session = Depends(get_db),
):
    delete_course(db, current_user.id, course_id)
    return {"message": "课程已删除"}


@router.get("/courses/{course_id}/students", response_model=List[StudentOut], summary="查看学员")
async def vlogger_course_students(
    course_id: int,
    current_user: User = Depends(require_role("vlogger")),
    db: Session = Depends(get_db),
):
    students = get_course_students(db, current_user.id, course_id)
    return students
