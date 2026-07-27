from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.users.models import AuthSession, Role, User, UserRole


def find_user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.username) == username.lower()))


def get_user_role(db: Session, user_id) -> str | None:
    return db.scalar(
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
    )


def find_session(db: Session, token_hash: str) -> AuthSession | None:
    return db.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash))

