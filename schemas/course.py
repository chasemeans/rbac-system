"""Course schemas."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CourseCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=256)
    description: str = Field("", max_length=1024)
    type: str = Field(..., pattern="^(online|offline)$")
    valid_days: int = Field(..., gt=0)


class CourseUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=256)
    description: Optional[str] = Field(None, max_length=1024)
    type: Optional[str] = Field(None, pattern="^(online|offline)$")
    valid_days: Optional[int] = Field(None, gt=0)


class CourseOut(BaseModel):
    id: int
    vlogger_id: int
    vlogger_name: Optional[str] = None
    title: str
    description: str
    type: str
    valid_days: int
    created_at: datetime

    class Config:
        from_attributes = True


class UserCourseOut(BaseModel):
    id: int
    course_id: int
    course_title: Optional[str] = None
    course_type: Optional[str] = None
    vlogger_name: Optional[str] = None
    purchased_at: datetime
    expires_at: datetime
    is_expired: bool = False

    class Config:
        from_attributes = True


class StudentOut(BaseModel):
    user_id: int
    username: str
    purchased_at: datetime
    expires_at: datetime
    is_expired: bool = False

    class Config:
        from_attributes = True
