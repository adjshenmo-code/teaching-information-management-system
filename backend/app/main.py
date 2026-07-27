from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.audit.router import router as audit_router
from app.auth.router import router as auth_router
from app.core.config import settings
from app.core.errors import AppError, app_error_handler, unexpected_error_handler
from app.core.middleware import RequestContextMiddleware
from app.courses.router import router as courses_router
from app.dashboard import router as dashboard_router
from app.database.base import Base
from app.database.model_registry import *  # noqa: F403
from app.database.session import engine
from app.grades.router import router as grades_router
from app.imports.router import router as imports_router
from app.student_comments.router import router as comments_router
from app.students.router import router as students_router
from app.teachers.router import router as teachers_router
from app.teaching_classes.router import router as classes_router
from app.teaching_evaluations.router import router as evaluations_router
from app.timetables.router import router as timetables_router
from app.users.router import router as users_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Campus Academic Management System API",
    version="0.1.0",
    docs_url=None if settings.app_env == "production" else "/api/docs",
    openapi_url=None if settings.app_env == "production" else "/api/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(RequestContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token", "X-Request-ID"],
)
app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(Exception, unexpected_error_handler)

api = APIRouter(prefix="/api/v1")


@api.get("/health/live")
def live():
    return {"status": "ok"}


@api.get("/health/ready")
def ready():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ready"}


for router in (
    auth_router,
    dashboard_router,
    users_router,
    courses_router,
    classes_router,
    timetables_router,
    grades_router,
    comments_router,
    evaluations_router,
    imports_router,
    audit_router,
    students_router,
    teachers_router,
):
    api.include_router(router)

app.include_router(api)

