"""SQLAlchemy models package — import all models so Base.metadata is populated."""

from models.user import Role, User  # noqa: F401
from models.permission import Permission, RolePermission  # noqa: F401
from models.application import VloggerApplication  # noqa: F401
from models.course import Course, UserCourse  # noqa: F401
from models.point import PointTask, PointLog  # noqa: F401
from models.feature import Feature  # noqa: F401
