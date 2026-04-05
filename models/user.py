"""Role and User models."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from database import Base
from config import now_cn


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(32), unique=True, nullable=False)  # admin / vlogger / user
    description = Column(String(256), default="")
    created_at = Column(DateTime, default=now_cn)

    # Relationships
    users = relationship("User", back_populates="role")
    role_permissions = relationship("RolePermission", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(256), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    points = Column(Integer, default=0)
    created_at = Column(DateTime, default=now_cn)
    updated_at = Column(DateTime, default=now_cn, onupdate=now_cn)

    # Relationships
    role = relationship("Role", back_populates="users")
    courses_created = relationship("Course", back_populates="vlogger")
    courses_purchased = relationship("UserCourse", back_populates="user")
    point_logs = relationship("PointLog", back_populates="user")
    applications = relationship("VloggerApplication", back_populates="user", foreign_keys="VloggerApplication.user_id")
