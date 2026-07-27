"""Initial schema and immutable-record protections."""

from alembic import op

from app.database.base import Base
from app.database import model_registry  # noqa: F401

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    if bind.dialect.name == "postgresql":
        op.execute(
            """
            CREATE OR REPLACE FUNCTION protect_immutable_rows()
            RETURNS trigger AS $$
            BEGIN
              RAISE EXCEPTION 'immutable records cannot be updated or deleted';
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        for table in ("audit_logs", "grade_histories", "student_comment_histories"):
            op.execute(
                f"""
                CREATE TRIGGER trg_{table}_immutable
                BEFORE UPDATE OR DELETE ON {table}
                FOR EACH ROW EXECUTE FUNCTION protect_immutable_rows();
                """
            )
        op.execute(
            """
            CREATE OR REPLACE FUNCTION protect_system_users()
            RETURNS trigger AS $$
            BEGIN
              IF TG_OP = 'DELETE' AND OLD.is_system_account THEN
                RAISE EXCEPTION 'system account cannot be deleted';
              END IF;
              IF TG_OP = 'UPDATE' AND OLD.is_system_account AND (
                NEW.username IS DISTINCT FROM OLD.username OR
                NEW.status IS DISTINCT FROM OLD.status OR
                NEW.is_system_account IS DISTINCT FROM OLD.is_system_account OR
                NEW.is_deletable IS DISTINCT FROM OLD.is_deletable OR
                NEW.username_editable IS DISTINCT FROM OLD.username_editable OR
                NEW.role_editable IS DISTINCT FROM OLD.role_editable
              ) THEN
                RAISE EXCEPTION 'protected system account fields cannot be changed';
              END IF;
              RETURN COALESCE(NEW, OLD);
            END;
            $$ LANGUAGE plpgsql;
            CREATE TRIGGER trg_users_system_protection
            BEFORE UPDATE OR DELETE ON users
            FOR EACH ROW EXECUTE FUNCTION protect_system_users();
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)

