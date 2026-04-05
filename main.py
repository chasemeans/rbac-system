"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from database import init_db, SessionLocal
from utils.seed import seed_all

from routers.auth import router as auth_router
from routers.admin import router as admin_router
from routers.vlogger import router as vlogger_router
from routers.course import router as course_router
from routers.point import router as point_router
from routers.feature import router as feature_router
from routers.application import router as application_router

app = FastAPI(
    title="RBAC 权限管理系统",
    description="基于角色的权限控制系统 — Admin / Vlogger / User",
    version="1.0.0",
)

# ─── Mount routers ───
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(vlogger_router)
app.include_router(course_router)
app.include_router(point_router)
app.include_router(feature_router)
app.include_router(application_router)

# ─── Static files ───
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse("static/index.html")


@app.on_event("startup")
def on_startup():
    """Initialize database and seed data on first run."""
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
