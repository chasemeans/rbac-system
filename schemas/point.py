"""Point schemas."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class PointTaskOut(BaseModel):
    id: int
    name: str
    description: str
    points: int
    task_type: str
    is_active: bool

    class Config:
        from_attributes = True


class PointLogOut(BaseModel):
    id: int
    task_id: Optional[int]
    points: int
    reason: str
    created_at: datetime

    class Config:
        from_attributes = True


class PointBalanceOut(BaseModel):
    user_id: int
    username: str
    points: int
