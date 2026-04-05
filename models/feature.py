"""Feature model — advanced features unlocked by points."""

from sqlalchemy import Column, Integer, String

from database import Base


class Feature(Base):
    __tablename__ = "features"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), unique=True, nullable=False)
    name = Column(String(128), nullable=False)
    required_points = Column(Integer, nullable=False)
    description = Column(String(256), default="")
