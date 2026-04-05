"""Application configuration."""

import os

# JWT Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "rbac-demo-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Database
DATABASE_URL = "sqlite:///./rbac.db"

# Default admin account
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"

# Timezone: UTC+8 (China Standard Time)
from datetime import datetime, timezone, timedelta
CN_TZ = timezone(timedelta(hours=8))

def now_cn():
    """Return current time in UTC+8, as naive datetime (for SQLite)."""
    return datetime.now(CN_TZ).replace(tzinfo=None)
