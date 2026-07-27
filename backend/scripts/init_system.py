from sqlalchemy import select

from app.auth.password import hash_password
from app.core.config import settings
from app.database import model_registry  # noqa: F401
from app.database.session import SessionLocal
from app.users.models import Role, User, UserRole


ROLE_DATA = [
    (1, "SYSTEM_ADMIN", "系统管理员"),
    (2, "TEACHER", "教师"),
    (3, "STUDENT", "学生"),
]


def initialize() -> None:
    if not settings.system_admin_initial_password:
        raise RuntimeError("SYSTEM_ADMIN_INITIAL_PASSWORD is required")
    with SessionLocal() as db:
        for role_id, code, name in ROLE_DATA:
            if not db.get(Role, role_id):
                db.add(Role(id=role_id, code=code, name=name))
        db.flush()
        admin_role_id = db.scalar(select(Role.id).where(Role.code == "SYSTEM_ADMIN"))
        for index in range(1, 4):
            username = f"admin0{index}"
            user = db.scalar(select(User).where(User.username == username))
            if user:
                continue
            user = User(
                username=username,
                password_hash=hash_password(settings.system_admin_initial_password),
                is_system_account=True,
                is_deletable=False,
                username_editable=False,
                role_editable=False,
                must_change_password=True,
            )
            db.add(user)
            db.flush()
            db.add(UserRole(user_id=user.id, role_id=admin_role_id))
        db.commit()


if __name__ == "__main__":
    initialize()
