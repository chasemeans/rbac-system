"""Point service — tasks, earning, idempotency, balance."""

from datetime import datetime, timezone, timedelta
from typing import List

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models.point import PointTask, PointLog
from models.user import User
from config import now_cn


def get_active_tasks(db: Session) -> List[PointTask]:
    return db.query(PointTask).filter(PointTask.is_active == True).all()  # noqa: E712


def complete_task(db: Session, user_id: int, task_id: int) -> PointLog:
    """Complete a task and earn points, with daily idempotency for daily tasks."""
    task = db.query(PointTask).filter(PointTask.id == task_id, PointTask.is_active == True).first()  # noqa: E712
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在或未激活")

    # Daily task idempotency check
    if task.task_type == "daily_login":
        now = now_cn()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        existing = db.query(PointLog).filter(
            PointLog.user_id == user_id,
            PointLog.task_id == task_id,
            PointLog.created_at >= today_start,
        ).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="今日已完成该任务")

    # Create log
    log = PointLog(
        user_id=user_id,
        task_id=task_id,
        points=task.points,
        reason=f"完成任务: {task.name}",
        created_at=now_cn(),
    )
    db.add(log)

    # Update user points
    user = db.query(User).filter(User.id == user_id).first()
    user.points += task.points
    db.commit()
    db.refresh(log)
    return log


def get_point_logs(db: Session, user_id: int) -> List[PointLog]:
    return (
        db.query(PointLog)
        .filter(PointLog.user_id == user_id)
        .order_by(PointLog.created_at.desc())
        .all()
    )


def get_balance(db: Session, user_id: int) -> dict:
    user = db.query(User).filter(User.id == user_id).first()
    return {"user_id": user.id, "username": user.username, "points": user.points}
