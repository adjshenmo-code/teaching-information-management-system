from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.audit.models import AuditLog
from app.auth.password import hash_password
from app.core.config import settings
from app.courses.models import Course
from app.database import model_registry  # noqa: F401
from app.database.session import SessionLocal
from app.enrollments.models import Enrollment
from app.grades.models import Grade
from app.student_comments.models import StudentComment
from app.students.models import Student
from app.teachers.models import Teacher
from app.teaching_classes.models import TeachingClass
from app.teaching_evaluations.models import EvaluationPeriod, TeachingEvaluation
from app.timetables.models import TimetableEntry
from app.users.models import Role, User, UserRole

ROLE_DATA = [
    (1, "SYSTEM_ADMIN", "系统管理员"),
    (2, "TEACHER", "教师"),
    (3, "STUDENT", "学生"),
]
COURSE_DATA = [
    ("CS201", "数据结构", "4.0", 64),
    ("CS202", "数据库原理", "3.5", 56),
    ("CS203", "计算机网络", "3.5", 56),
    ("CS204", "软件工程", "3.0", 48),
    ("CS205", "操作系统", "4.0", 64),
    ("CS206", "Web 应用安全", "2.5", 40),
]


def ensure_user(db, username: str, password: str, role_code: str, *, system=False):
    user = db.scalar(select(User).where(User.username == username))
    if user:
        return user
    user = User(
        username=username,
        password_hash=hash_password(password),
        is_system_account=system,
        is_deletable=not system,
        username_editable=not system,
        role_editable=False,
        must_change_password=False,
    )
    db.add(user)
    db.flush()
    role_id = db.scalar(select(Role.id).where(Role.code == role_code))
    db.add(UserRole(user_id=user.id, role_id=role_id))
    return user


def seed() -> None:
    if settings.app_env == "production":
        raise RuntimeError("Demo data cannot be seeded in production")
    if not settings.system_admin_initial_password:
        raise RuntimeError("SYSTEM_ADMIN_INITIAL_PASSWORD is required to initialize system accounts")
    with SessionLocal() as db:
        for role_id, code, name in ROLE_DATA:
            if not db.get(Role, role_id):
                db.add(Role(id=role_id, code=code, name=name))
        db.flush()
        admins = [
            ensure_user(
                db,
                f"admin0{i}",
                settings.system_admin_initial_password,
                "SYSTEM_ADMIN",
                system=True,
            )
            for i in range(1, 4)
        ]
        # Keep one local portfolio account immediately usable. Production never
        # runs this demo seeder, so all protected accounts must change passwords.
        admins[0].must_change_password = False
        teachers: list[Teacher] = []
        teacher_names = ["张予安", "林知远", "周明桐", "陈砚秋", "许嘉禾"]
        for index, name in enumerate(teacher_names, start=1):
            user = ensure_user(db, f"teacher{index:02d}", settings.demo_password, "TEACHER")
            teacher = db.scalar(select(Teacher).where(Teacher.user_id == user.id))
            if not teacher:
                teacher = Teacher(
                    user_id=user.id,
                    employee_no=f"T2026{index:03d}",
                    name=name,
                    department="计算机学院",
                    title="讲师" if index > 2 else "副教授",
                )
                db.add(teacher)
                db.flush()
            teachers.append(teacher)
        students: list[Student] = []
        family = ["李", "王", "赵", "周", "陈", "刘", "林", "徐", "孙", "许"]
        given = ["明远", "思涵", "安然"]
        for index in range(1, 31):
            user = ensure_user(db, f"student{index:03d}", settings.demo_password, "STUDENT")
            student = db.scalar(select(Student).where(Student.user_id == user.id))
            if not student:
                student = Student(
                    user_id=user.id,
                    student_no=f"2026{index:04d}",
                    name=f"{family[(index - 1) % 10]}{given[(index - 1) % 3]}",
                    major="计算机科学与技术",
                    cohort_year=2026,
                    class_name=f"计科{1 + (index - 1) // 15}班",
                )
                db.add(student)
                db.flush()
            students.append(student)
        courses: list[Course] = []
        for code, name, credit, hours in COURSE_DATA:
            course = db.scalar(select(Course).where(Course.course_code == code))
            if not course:
                course = Course(
                    course_code=code,
                    name=name,
                    credit=Decimal(credit),
                    total_hours=hours,
                    department="计算机学院",
                )
                db.add(course)
                db.flush()
            courses.append(course)
        classes: list[TeachingClass] = []
        for index, course in enumerate(courses, start=1):
            code = f"2026-SP-{index:02d}"
            item = db.scalar(select(TeachingClass).where(TeachingClass.class_code == code))
            if not item:
                item = TeachingClass(
                    class_code=code,
                    course_id=course.id,
                    teacher_id=teachers[(index - 1) % len(teachers)].id,
                    academic_year="2025-2026",
                    semester="SPRING",
                    capacity=45,
                )
                db.add(item)
                db.flush()
            classes.append(item)
            if not db.scalar(
                select(TimetableEntry).where(TimetableEntry.teaching_class_id == item.id)
            ):
                db.add(
                    TimetableEntry(
                        teaching_class_id=item.id,
                        weekday=index if index <= 5 else 3,
                        start_period=1 + ((index - 1) % 4) * 2,
                        end_period=2 + ((index - 1) % 4) * 2,
                        week_start=1,
                        week_end=16,
                        week_pattern="ALL",
                        location=f"知行楼 {200 + index}",
                    )
                )
        for student_index, student in enumerate(students):
            for offset in range(3):
                teaching_class = classes[(student_index + offset) % len(classes)]
                enrollment = db.scalar(
                    select(Enrollment).where(
                        Enrollment.student_id == student.id,
                        Enrollment.teaching_class_id == teaching_class.id,
                    )
                )
                if not enrollment:
                    enrollment = Enrollment(
                        student_id=student.id,
                        teaching_class_id=teaching_class.id,
                        created_by=admins[0].id,
                    )
                    db.add(enrollment)
                    db.flush()
                if not db.scalar(
                    select(Grade).where(
                        Grade.student_id == student.id,
                        Grade.teaching_class_id == teaching_class.id,
                    )
                ):
                    usual = Decimal(72 + ((student_index * 3 + offset) % 24))
                    exam = Decimal(68 + ((student_index * 5 + offset) % 29))
                    final = (usual * Decimal("0.4") + exam * Decimal("0.6")).quantize(Decimal("0.01"))
                    db.add(
                        Grade(
                            student_id=student.id,
                            teaching_class_id=teaching_class.id,
                            usual_score=usual,
                            exam_score=exam,
                            final_score=final,
                            status="PUBLISHED",
                            created_by=admins[0].id,
                            updated_by=admins[0].id,
                        )
                    )
        period = db.scalar(
            select(EvaluationPeriod).where(
                EvaluationPeriod.academic_year == "2025-2026",
                EvaluationPeriod.semester == "SPRING",
            )
        )
        if not period:
            period = EvaluationPeriod(
                academic_year="2025-2026",
                semester="SPRING",
                opens_at=datetime.now(timezone.utc) - timedelta(days=30),
                closes_at=datetime.now(timezone.utc) + timedelta(days=30),
                status="OPEN",
                created_by=admins[0].id,
            )
            db.add(period)
            db.flush()
        for index, student in enumerate(students[:12]):
            teaching_class = classes[index % len(classes)]
            owner = teachers[(index % len(classes)) % len(teachers)]
            comment = db.scalar(
                select(StudentComment).where(
                    StudentComment.student_id == student.id,
                    StudentComment.teaching_class_id == teaching_class.id,
                )
            )
            if not comment:
                comment = StudentComment(
                        student_id=student.id,
                        teaching_class_id=teaching_class.id,
                        learning_attitude="学习态度认真，能主动完成课前准备。",
                        class_performance="课堂参与积极，讨论中表达清晰。",
                        homework_completion="作业按时完成，代码规范。",
                        comment="建议继续加强复杂问题的拆解与复盘。",
                        created_by=owner.user_id,
                        updated_by=owner.user_id,
                )
                db.add(comment)
            else:
                comment.created_by = owner.user_id
                comment.updated_by = owner.user_id
            enrollment = db.scalar(
                select(Enrollment).where(
                    Enrollment.student_id == student.id,
                    Enrollment.teaching_class_id == teaching_class.id,
                )
            )
            if enrollment and not db.scalar(
                select(TeachingEvaluation).where(
                    TeachingEvaluation.student_id == student.id,
                    TeachingEvaluation.teaching_class_id == teaching_class.id,
                )
            ):
                db.add(
                    TeachingEvaluation(
                        evaluation_period_id=period.id,
                        student_id=student.id,
                        teaching_class_id=teaching_class.id,
                        rating=4 + (index % 2),
                        teaching_attitude=5,
                        teaching_content=4,
                        teaching_method=4 + (index % 2),
                        comment="课程结构清晰，案例与练习衔接自然。",
                        status="SUBMITTED",
                        submitted_at=datetime.now(timezone.utc) - timedelta(days=index),
                    )
                )
        if not db.scalar(select(AuditLog.id).limit(1)):
            for index, action in enumerate(
                ["CREATE_USER", "IMPORT_TIMETABLE", "CREATE_GRADE", "UPDATE_GRADE", "VIEW_GRADES"]
            ):
                db.add(
                    AuditLog(
                        request_id=f"00000000-0000-0000-0000-{index:012d}",
                        actor_user_id=admins[0].id,
                        actor_role="SYSTEM_ADMIN",
                        action=action,
                        target_type="demo",
                        target_id=str(index),
                        request_method="SEED",
                        request_path="/scripts/seed-demo",
                        result="SUCCESS",
                        status_code=200,
                    )
                )
        db.commit()
    print("Demo data is ready: admin01 / teacher01 / student001")


if __name__ == "__main__":
    seed()
