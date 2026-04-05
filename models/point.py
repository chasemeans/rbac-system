"""PointTask and PointLog models."""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from database import Base
from config import now_cn


class PointTask(Base):
    __tablename__ = "point_tasks"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    description = Column(String(512), default="")
    points = Column(Integer, nullable=False)          # reward points
    task_type = Column(String(32), nullable=False)     # daily_login / share / comment
    is_active = Column(Boolean, default=True)

    # Relationships
    logs = relationship("PointLog", back_populates="task")


class PointLog(Base):
    __tablename__ = "point_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    task_id = Column(Integer, ForeignKey("point_tasks.id"), nullable=True)
    points = Column(Integer, nullable=False)       # delta (+/-)
    reason = Column(String(256), default="")
    created_at = Column(DateTime, default=now_cn)

    # Relationships
    user = relationship("User", back_populates="point_logs")
    task = relationship("PointTask", back_populates="logs")
