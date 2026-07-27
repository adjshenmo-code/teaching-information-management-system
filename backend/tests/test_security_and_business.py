from io import BytesIO
from uuid import UUID

from openpyxl import Workbook
from sqlalchemy import select

from app.audit.models import AuditLog
from app.database.session import SessionLocal
from app.grades.models import Grade, GradeHistory
from app.teaching_evaluations.models import TeachingEvaluation
from app.users.models import User
from tests.conftest import PASSWORD, login


def test_health_is_available(client):
    assert client.get("/api/v1/health/live").json() == {"status": "ok"}
    assert client.get("/api/v1/health/ready").status_code == 200


def test_unauthenticated_business_api_is_rejected(client):
    response = client.get("/api/v1/student/me/grades")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


def test_student_cannot_use_admin_or_teacher_api(client):
    login(client, "student001")
    assert client.get("/api/v1/admin/users").status_code == 403
    assert client.get("/api/v1/teacher/me/classes").status_code == 403


def test_teacher_cannot_use_admin_api(client):
    login(client, "teacher01")
    assert client.get("/api/v1/admin/users").status_code == 403


def test_teacher_cannot_view_another_teachers_class(client, seeded):
    login(client, "teacher01")
    response = client.get(
        f"/api/v1/teacher/me/classes/{seeded['other_class_id']}/students"
    )
    assert response.status_code == 403
    with SessionLocal() as db:
        denied = db.scalar(
            select(AuditLog).where(
                AuditLog.actor_user_id == seeded["teacher_user_id"],
                AuditLog.action == "ACCESS_DENIED",
                AuditLog.target_id == str(seeded["other_class_id"]),
            )
        )
        assert denied is not None


def test_system_admin_cannot_be_disabled(client, seeded):
    headers = login(client, "admin01")
    response = client.put(
        f"/api/v1/admin/users/{seeded['admin_id']}/status",
        json={"status": "DISABLED"},
        headers=headers,
    )
    assert response.status_code == 403
    with SessionLocal() as db:
        assert db.get(User, seeded["admin_id"]).status == "ACTIVE"


def test_system_admin_username_has_no_mutation_endpoint(client, seeded):
    headers = login(client, "admin01")
    response = client.put(
        f"/api/v1/admin/users/{seeded['admin_id']}",
        json={"username": "renamed-admin"},
        headers=headers,
    )
    assert response.status_code in {404, 405}
    with SessionLocal() as db:
        assert db.get(User, seeded["admin_id"]).username == "admin01"


def test_csrf_is_required_for_state_changes(client, seeded):
    login(client, "admin01")
    response = client.put(
        f"/api/v1/admin/users/{seeded['student_user_id']}/status",
        json={"status": "DISABLED"},
        headers={"X-CSRF-Token": "wrong-token"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_VALIDATION_FAILED"


def test_sql_injection_payload_is_plain_data(client):
    for payload in ["' OR 1=1 --", "admin'--", "1 UNION SELECT"]:
        response = client.post(
            "/api/v1/auth/login",
            json={"username": payload, "password": PASSWORD},
        )
        assert response.status_code == 422


def test_grade_score_range_is_enforced(client, seeded):
    headers = login(client, "teacher01")
    for usual, exam in [("-0.01", "90"), ("80", "100.01")]:
        response = client.post(
            f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades",
            json={
                "student_id": str(seeded["student_id"]),
                "usual_score": usual,
                "exam_score": exam,
            },
            headers=headers,
        )
        assert response.status_code == 422


def test_grade_creation_calculates_final_on_server(client, seeded):
    headers = login(client, "teacher01")
    response = client.post(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades",
        json={"student_id": str(seeded["student_id"]), "usual_score": "80", "exam_score": "90"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["data"]["final_score"] == "86.00"


def test_grade_update_requires_reason_and_writes_history(client, seeded):
    headers = login(client, "teacher01")
    created = client.post(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades",
        json={"student_id": str(seeded["student_id"]), "usual_score": "80", "exam_score": "90"},
        headers=headers,
    ).json()["data"]
    missing = client.patch(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades/{created['id']}",
        json={"usual_score": "88", "exam_score": "92", "reason": "", "version": 1},
        headers=headers,
    )
    assert missing.status_code == 422
    updated = client.patch(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades/{created['id']}",
        json={"usual_score": "88", "exam_score": "92", "reason": "复核试卷更正", "version": 1},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    with SessionLocal() as db:
        assert db.scalar(
            select(GradeHistory).where(GradeHistory.grade_id == UUID(created["id"]))
        ) is not None


def test_non_owner_teacher_cannot_modify_grade(client, seeded):
    headers = login(client, "teacher01")
    created = client.post(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades",
        json={"student_id": str(seeded["student_id"]), "usual_score": "80", "exam_score": "90"},
        headers=headers,
    ).json()["data"]
    client.post("/api/v1/auth/logout", headers=headers)
    other_headers = login(client, "teacher02")
    response = client.patch(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades/{created['id']}",
        json={"usual_score": "99", "exam_score": "99", "reason": "越权尝试", "version": 1},
        headers=other_headers,
    )
    assert response.status_code == 403
    with SessionLocal() as db:
        assert str(db.get(Grade, UUID(created["id"])).final_score) == "86.00"


def test_locked_grade_cannot_be_modified(client, seeded):
    teacher_headers = login(client, "teacher01")
    created = client.post(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades",
        json={"student_id": str(seeded["student_id"]), "usual_score": "80", "exam_score": "90"},
        headers=teacher_headers,
    ).json()["data"]
    published = client.post(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades/{created['id']}/publish",
        json={"version": 1, "reason": "教师确认发布"},
        headers=teacher_headers,
    )
    assert published.status_code == 200
    client.post("/api/v1/auth/logout", headers=teacher_headers)
    admin_headers = login(client, "admin01")
    locked = client.post(
        f"/api/v1/admin/grades/{created['id']}/lock",
        json={"version": 2, "reason": "归档锁定成绩"},
        headers=admin_headers,
    )
    assert locked.status_code == 200
    client.post("/api/v1/auth/logout", headers=admin_headers)
    teacher_headers = login(client, "teacher01")
    response = client.patch(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/grades/{created['id']}",
        json={"usual_score": "88", "exam_score": "92", "reason": "锁定后修改", "version": 3},
        headers=teacher_headers,
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "GRADE_LOCKED"


def test_student_cannot_evaluate_unenrolled_class(client, seeded):
    headers = login(client, "student001")
    response = client.post(
        "/api/v1/student/me/evaluations",
        json={
            "teaching_class_id": str(seeded["other_class_id"]),
            "rating": 5,
            "teaching_attitude": 5,
            "teaching_content": 5,
            "teaching_method": 5,
            "comment": "越权",
            "submit": True,
        },
        headers=headers,
    )
    assert response.status_code == 403


def test_student_cannot_submit_duplicate_evaluation(client, seeded):
    headers = login(client, "student001")
    payload = {
        "teaching_class_id": str(seeded["own_class_id"]),
        "rating": 5,
        "teaching_attitude": 5,
        "teaching_content": 4,
        "teaching_method": 4,
        "comment": "课程结构清晰",
        "submit": True,
    }
    assert client.post("/api/v1/student/me/evaluations", json=payload, headers=headers).status_code == 201
    duplicate = client.post("/api/v1/student/me/evaluations", json=payload, headers=headers)
    assert duplicate.status_code == 409
    with SessionLocal() as db:
        assert len(db.scalars(select(TeachingEvaluation)).all()) == 1


def test_teacher_anonymous_evaluation_response_has_no_identity(client, seeded):
    student_headers = login(client, "student001")
    payload = {
        "teaching_class_id": str(seeded["own_class_id"]),
        "rating": 5,
        "teaching_attitude": 5,
        "teaching_content": 4,
        "teaching_method": 4,
        "comment": "匿名反馈",
        "submit": True,
    }
    client.post("/api/v1/student/me/evaluations", json=payload, headers=student_headers)
    client.post("/api/v1/auth/logout", headers=student_headers)
    teacher_headers = login(client, "teacher01")
    response = client.get(
        f"/api/v1/teacher/me/classes/{seeded['own_class_id']}/evaluations",
        headers=teacher_headers,
    )
    assert response.status_code == 200
    serialized = response.json()["data"][0]
    assert "student_id" not in serialized
    assert "student_name" not in serialized
    assert "student_no" not in serialized


def test_xss_payload_is_stored_as_inert_text(client, seeded):
    headers = login(client, "student001")
    payload = "<script>alert('x')</script>"
    response = client.post(
        "/api/v1/student/me/evaluations",
        json={
            "teaching_class_id": str(seeded["own_class_id"]),
            "rating": 5,
            "teaching_attitude": 5,
            "teaching_content": 5,
            "teaching_method": 5,
            "comment": payload,
            "submit": True,
        },
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["data"]["comment"] == payload


def test_empty_or_wrong_import_file_is_rejected(client):
    headers = login(client, "admin01")
    empty = client.post(
        "/api/v1/admin/imports/timetable",
        files={"file": ("empty.xlsx", b"", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=headers,
    )
    wrong = client.post(
        "/api/v1/admin/imports/timetable",
        files={"file": ("payload.txt", b"not an xlsx", "text/plain")},
        headers=headers,
    )
    assert empty.status_code in {400, 422}
    assert wrong.status_code in {400, 422}


def test_formula_cell_import_is_rejected(client):
    headers = login(client, "admin01")
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(
        ["class_code", "academic_year", "semester", "weekday", "start_period", "end_period",
         "week_start", "week_end", "week_pattern", "location"]
    )
    sheet.append(["CLASS-A", "2025-2026", "SPRING", "=1+1", 1, 2, 1, 16, "ALL", "A101"])
    buffer = BytesIO()
    workbook.save(buffer)
    response = client.post(
        "/api/v1/admin/imports/timetable",
        files={"file": ("timetable.xlsx", buffer.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=headers,
    )
    assert response.status_code == 422
