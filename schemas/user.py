"""User & Auth schemas."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Role ----------
class RoleOut(BaseModel):
    id: int
    name: str
    description: str

    class Config:
        from_attributes = True


# ---------- User ----------
class UserOut(BaseModel):
    id: int
    username: str
    role: RoleOut
    points: int
    permissions: List[str] = []
    created_at: datetime

    class Config:
        from_attributes = True


class UserBrief(BaseModel):
    id: int
    username: str
    role_name: str
    points: int

    class Config:
        from_attributes = True


# ---------- Admin: change role ----------
class ChangeRoleRequest(BaseModel):
    role_id: int


# ---------- Vlogger Application ----------
class ApplicationCreateRequest(BaseModel):
    reason: str = Field(..., min_length=10, max_length=512)


class ApplicationReviewRequest(BaseModel):
    status: str = Field(..., pattern="^(approved|rejected)$")


class ApplicationOut(BaseModel):
    id: int
    user_id: int
    username: Optional[str] = None
    reason: str
    status: str
    reviewed_by: Optional[int] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
