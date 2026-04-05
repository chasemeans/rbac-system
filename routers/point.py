"""Point router — tasks, complete, logs, balance."""

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from middleware.auth import get_current_user
from models.user import User
from schemas.point import PointTaskOut, PointLogOut, PointBalanceOut
from services.point_service import get_active_tasks, complete_task, get_point_logs, get_balance

router = APIRouter(prefix="/api/points", tags=["积分"])


@router.get("/tasks", response_model=List[PointTaskOut], summary="查看任务列表")
async def list_tasks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_active_tasks(db)


@router.post("/tasks/{task_id}/complete", response_model=PointLogOut, summary="完成任务")
async def do_complete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return complete_task(db, current_user.id, task_id)


@router.get("/logs", response_model=List[PointLogOut], summary="积分记录")
async def list_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_point_logs(db, current_user.id)


@router.get("/balance", response_model=PointBalanceOut, summary="积分余额")
async def balance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_balance(db, current_user.id)
