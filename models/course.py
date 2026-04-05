"""Course and UserCourse (enrollment) models."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from database import Base
from config import now_cn


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    vlogger_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(256), nullable=False)
    description = Column(String(1024), default="")
    type = Column(String(16), nullable=False)  # online / offline
    valid_days = Column(Integer, nullable=False)  # validity period from purchase
    created_at = Column(DateTime, default=now_cn)

    # Relationships
    vlogger = relationship("User", back_populates="courses_created")
    enrollments = relationship("UserCourse", back_populates="course")


class UserCourse(Base):
    __tablename__ = "user_courses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    purchased_at = Column(DateTime, default=now_cn)
    expires_at = Column(DateTime, nullable=False)  # purchased_at + valid_days

    # Relationships
    user = relationship("User", back_populates="courses_purchased")
    course = relationship("Course", back_populates="enrollments")
