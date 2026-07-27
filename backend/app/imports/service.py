import hashlib
import json
from datetime import datetime, timezone

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.actions import IMPORT_TIMETABLE, IMPORT_USERS
from app.audit.service import record_event
from app.auth.password import hash_password
from app.core.errors import AppError
from app.imports.excel_reader import read_xlsx
from app.imports.models import ImportError, ImportJob, ImportStagingRow
from app.imports.repository import job_rows
from app.students.models import Student
from app.teachers.models import Teacher
from app.teaching_classes.models import TeachingClass
from app.timetables.models import TimetableEntry
from app.users.models import User, UserRole
from app.users.repository import role_id

USER_HEADERS = ["role", "username", "initial_password", "identifier", "name", "department_or_major"]
TIMETABLE_HEADERS = [
    "class_code",
    "academic_year",
    "semester",
    "weekday",
    "start_period",
    "end_period",
    "week_start",
    "week_end",
    "week_pattern",
    "location",
]


def stage_import(db: Session, request: Request, content: bytes, filename: str, kind: str, actor_id):
    required = USER_HEADERS if kind == "USERS" else TIMETABLE_HEADERS
    parsed = read_xlsx(content, required)
    job = ImportJob(
        import_type=kind,
        status="VALIDATING",
        original_filename=filename.replace("\\", "_").replace("/", "_")[:255],
        file_sha256=hashlib.sha256(content).hexdigest(),
        file_size=len(content),
        total_rows=len(parsed),
        created_by=actor_id,
    )
    db.add(job)
    db.flush()
    errors = 0
    seen: set[str] = set()
    for row_number, raw in parsed:
        normalized = {key: (value.strip() if isinstance(value, str) else value) for key, value in raw.items()}
        row_errors: list[tuple[str, str, str]] = []
        if kind == "USERS":
            role = str(normalized.get("role", "")).upper()
            username = str(normalized.get("username", "")).lower()
            identifier = str(normalized.get("identifier", ""))
            if role not in {"TEACHER", "STUDENT"}:
                row_errors.append(("role", "INVALID_ROLE", "角色只能是 TEACHER 或 STUDENT"))
            if not username or len(username) > 64:
                row_errors.append(("username", "INVALID_USERNAME", "用户名格式不正确"))
            if len(str(normalized.get("initial_password", ""))) < 10:
                row_errors.append(("initial_password", "WEAK_PASSWORD", "初始密码至少 10 位"))
            key = f"{role}:{username}:{identifier}"
        else:
            for numeric in ("weekday", "start_period", "end_period", "week_start", "week_end"):
                try:
                    normalized[numeric] = int(normalized[numeric])
                except (ValueError, TypeError, KeyError):
                    row_errors.append((numeric, "INVALID_NUMBER", "必须是整数"))
            if isinstance(normalized.get("weekday"), int) and not 1 <= normalized["weekday"] <= 7:
                row_errors.append(("weekday", "INVALID_WEEKDAY", "星期必须为 1 至 7"))
            if str(normalized.get("week_pattern", "")).upper() not in {"ALL", "ODD", "EVEN"}:
                row_errors.append(("week_pattern", "INVALID_PATTERN", "周模式无效"))
            key = json.dumps(normalized, sort_keys=True, default=str, ensure_ascii=False)
        if key in seen:
            row_errors.append(("*", "DUPLICATE_ROW", "文件内存在重复记录"))
        seen.add(key)
        for field, code, message in row_errors:
            db.add(
                ImportError(
                    job_id=job.id,
                    row_number=row_number,
                    field_name=field,
                    error_code=code,
                    message=message,
                )
            )
        errors += len(row_errors)
        db.add(
            ImportStagingRow(
                job_id=job.id,
                row_number=row_number,
                normalized_data=normalized,
                row_hash=hashlib.sha256(key.encode()).hexdigest(),
                is_valid=not row_errors,
            )
        )
    job.error_rows = errors
    job.valid_rows = len(parsed) if errors == 0 else sum(
        1 for _row_number, _raw in parsed
    ) - len({error.row_number for error in db.new if isinstance(error, ImportError)})
    job.status = "READY" if errors == 0 else "INVALID"
    job.validated_at = datetime.now(timezone.utc)
    record_event(
        db,
        request,
        action=IMPORT_USERS if kind == "USERS" else IMPORT_TIMETABLE,
        actor_user_id=actor_id,
        actor_role="SYSTEM_ADMIN",
        target_type="import_job",
        target_id=job.id,
        new_data={"status": job.status, "rows": job.total_rows, "errors": errors},
        status_code=201,
    )
    db.commit()
    db.refresh(job)
    return job


def confirm_import(db: Session, request: Request, job: ImportJob, version: int, actor_id):
    if job.status != "READY" or job.version != version:
        raise AppError("IMPORT_NOT_READY", "导入任务状态或版本已变化", 409)
    rows = job_rows(db, job.id)
    try:
        job.status = "COMMITTING"
        if job.import_type == "USERS":
            for staged in rows:
                data = staged.normalized_data
                role_code = str(data["role"]).upper()
                user = User(
                    username=str(data["username"]).lower(),
                    password_hash=hash_password(str(data["initial_password"])),
                    must_change_password=True,
                )
                db.add(user)
                db.flush()
                db.add(UserRole(user_id=user.id, role_id=role_id(db, role_code), granted_by=actor_id))
                if role_code == "TEACHER":
                    db.add(
                        Teacher(
                            user_id=user.id,
                            employee_no=str(data["identifier"]),
                            name=str(data["name"]),
                            department=str(data["department_or_major"]),
                        )
                    )
                else:
                    db.add(
                        Student(
                            user_id=user.id,
                            student_no=str(data["identifier"]),
                            name=str(data["name"]),
                            major=str(data["department_or_major"]),
                            cohort_year=int(data.get("cohort_year") or datetime.now().year),
                            class_name=str(data.get("class_name") or ""),
                        )
                    )
        else:
            for staged in rows:
                data = staged.normalized_data
                teaching_class = db.scalar(
                    select(TeachingClass).where(
                        TeachingClass.class_code == str(data["class_code"]),
                        TeachingClass.academic_year == str(data["academic_year"]),
                        TeachingClass.semester == str(data["semester"]).upper(),
                    )
                )
                if not teaching_class:
                    raise AppError(
                        "INVALID_REFERENCE",
                        f"第 {staged.row_number} 行教学班不存在",
                        422,
                    )
                db.add(
                    TimetableEntry(
                        teaching_class_id=teaching_class.id,
                        weekday=int(data["weekday"]),
                        start_period=int(data["start_period"]),
                        end_period=int(data["end_period"]),
                        week_start=int(data["week_start"]),
                        week_end=int(data["week_end"]),
                        week_pattern=str(data["week_pattern"]).upper(),
                        location=str(data["location"]),
                        source_import_job_id=job.id,
                    )
                )
        job.status = "COMPLETED"
        job.version += 1
        job.confirmed_at = datetime.now(timezone.utc)
        job.completed_at = job.confirmed_at
        record_event(
            db,
            request,
            action=IMPORT_USERS if job.import_type == "USERS" else IMPORT_TIMETABLE,
            actor_user_id=actor_id,
            actor_role="SYSTEM_ADMIN",
            target_type="import_job",
            target_id=job.id,
            new_data={"status": "COMPLETED", "rows": len(rows)},
        )
        db.commit()
    except (IntegrityError, AppError) as exc:
        db.rollback()
        current = db.get(ImportJob, job.id)
        if current:
            current.status = "FAILED"
            current.version += 1
            db.commit()
        if isinstance(exc, AppError):
            raise
        raise AppError("IMPORT_CONFLICT", "正式写入失败，全部数据已回滚", 409) from exc
