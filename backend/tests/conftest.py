import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["APP_ENV"] = "test"
os.environ["SESSION_COOKIE_SECURE"] = "false"

from app.auth.password import hash_password  # noqa: E402
from app.courses.models import Course  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.enrollments.models import Enrollment  # noqa: E402
from app.main import app  # noqa: E402
from app.students.models import Student  # noqa: E402
from app.teachers.models import Teacher  # noqa: E402
from app.teaching_classes.models import TeachingClass  # noqa: E402
from app.teaching_evaluations.models import EvaluationPeriod  # noqa: E402
from app.users.models import Role, User, UserRole  # noqa: E402

PASSWORD = "Campus-Test-2026!"


def add_user(db, username: str, role_id: int, *, system: bool = False):
    user = User(
        username=username,
        password_hash=hash_password(PASSWORD),
        must_change_password=False,
        is_system_account=system,
        is_deletable=not system,
        username_editable=not system,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role_id))
    return user


@pytest.fixture()
def seeded():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.add_all(
            [
                Role(id=1, code="SYSTEM_ADMIN", name="管理员"),
                Role(id=2, code="TEACHER", name="教师"),
                Role(id=3, code="STUDENT", name="学生"),
            ]
        )
        db.flush()
        admin = add_user(db, "admin01", 1, system=True)
        teacher_user = add_user(db, "teacher01", 2)
        other_teacher_user = add_user(db, "teacher02", 2)
        student_user = add_user(db, "student001", 3)
        other_student_user = add_user(db, "student002", 3)
        teacher = Teacher(
            user_id=teacher_user.id,
            employee_no="T001",
            name="张老师",
            department="计算机学院",
        )
        other_teacher = Teacher(
            user_id=other_teacher_user.id,
            employee_no="T002",
            name="林老师",
            department="计算机学院",
        )
        student = Student(
            user_id=student_user.id,
            student_no="S001",
            name="李同学",
            major="计算机科学",
            cohort_year=2026,
        )
        other_student = Student(
            user_id=other_student_user.id,
            student_no="S002",
            name="王同学",
            major="计算机科学",
            cohort_year=2026,
        )
        db.add_all([teacher, other_teacher, student, other_student])
        db.flush()
        course = Course(
            course_code="CS201",
            name="数据结构",
            credit=Decimal("4.0"),
            total_hours=64,
            department="计算机学院",
        )
        db.add(course)
        db.flush()
        own_class = TeachingClass(
            class_code="CLASS-A",
            course_id=course.id,
            teacher_id=teacher.id,
            academic_year="2025-2026",
            semester="SPRING",
        )
        other_class = TeachingClass(
            class_code="CLASS-B",
            course_id=course.id,
            teacher_id=other_teacher.id,
            academic_year="2025-2026",
            semester="SPRING",
        )
        db.add_all([own_class, other_class])
        db.flush()
        db.add(
            Enrollment(
                student_id=student.id,
                teaching_class_id=own_class.id,
                created_by=admin.id,
            )
        )
        db.add(
            EvaluationPeriod(
                academic_year="2025-2026",
                semester="SPRING",
                opens_at=datetime.now(timezone.utc) - timedelta(days=1),
                closes_at=datetime.now(timezone.utc) + timedelta(days=1),
                status="OPEN",
                created_by=admin.id,
            )
        )
        db.commit()
        result = {
            "admin_id": admin.id,
            "teacher_user_id": teacher_user.id,
            "other_teacher_user_id": other_teacher_user.id,
            "student_user_id": student_user.id,
            "other_student_user_id": other_student_user.id,
            "teacher_id": teacher.id,
            "other_teacher_id": other_teacher.id,
            "student_id": student.id,
            "other_student_id": other_student.id,
            "own_class_id": own_class.id,
            "other_class_id": other_class.id,
        }
    return result


@pytest.fixture()
def client(seeded):
    # Table setup is handled by the seeded fixture, so tests do not need to
    # enter the ASGI lifespan context on every case.
    yield TestClient(app)


def login(client: TestClient, username: str):
    response = client.post("/api/v1/auth/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200, response.text
    csrf = response.cookies.get("campus_csrf")
    assert csrf
    return {"X-CSRF-Token": csrf}
