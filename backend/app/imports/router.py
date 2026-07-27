from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.config import settings
from app.core.errors import AppError
from app.core.responses import ok
from app.database.session import get_db
from app.imports.repository import get_job, job_errors, job_rows
from app.imports.schemas import ImportConfirm
from app.imports.service import confirm_import, stage_import

router = APIRouter(prefix="/admin/imports", tags=["imports"])
admin_only = require_roles("SYSTEM_ADMIN")


async def upload_file(file: UploadFile) -> bytes:
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise AppError("INVALID_FILE_TYPE", "只支持 .xlsx 文件", 400)
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise AppError("FILE_TOO_LARGE", "上传文件超过大小限制", 413)
    return content


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def import_users(
    request: Request,
    principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
):
    job = stage_import(
        db, request, await upload_file(file), file.filename or "users.xlsx", "USERS", principal.user.id
    )
    return ok({"id": str(job.id), "status": job.status, "errors": job.error_rows}, request.state.request_id)


@router.post("/timetable", status_code=status.HTTP_201_CREATED)
async def import_timetable(
    request: Request,
    principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
):
    job = stage_import(
        db,
        request,
        await upload_file(file),
        file.filename or "timetable.xlsx",
        "TIMETABLE",
        principal.user.id,
    )
    return ok({"id": str(job.id), "status": job.status, "errors": job.error_rows}, request.state.request_id)


def checked_job(db: Session, job_id: UUID):
    job = get_job(db, job_id)
    if not job:
        raise AppError("NOT_FOUND", "导入任务不存在", 404)
    return job


@router.get("/{job_id}")
def import_job(
    job_id: UUID,
    request: Request,
    _principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    job = checked_job(db, job_id)
    return ok(
        {
            "id": str(job.id),
            "import_type": job.import_type,
            "status": job.status,
            "total_rows": job.total_rows,
            "valid_rows": job.valid_rows,
            "error_rows": job.error_rows,
            "version": job.version,
        },
        request.state.request_id,
    )


@router.get("/{job_id}/errors")
def import_error_list(
    job_id: UUID,
    request: Request,
    _principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    checked_job(db, job_id)
    return ok(
        [
            {
                "row_number": row.row_number,
                "field_name": row.field_name,
                "error_code": row.error_code,
                "message": row.message,
            }
            for row in job_errors(db, job_id)
        ],
        request.state.request_id,
    )


@router.get("/{job_id}/preview")
def import_preview(
    job_id: UUID,
    request: Request,
    _principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    checked_job(db, job_id)
    return ok(
        [{"row_number": row.row_number, "data": row.normalized_data} for row in job_rows(db, job_id)[:100]],
        request.state.request_id,
    )


@router.post("/{job_id}/confirm")
def confirm(
    job_id: UUID,
    payload: ImportConfirm,
    request: Request,
    principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    confirm_import(db, request, checked_job(db, job_id), payload.version, principal.user.id)
    return ok({"message": "导入完成"}, request.state.request_id)

