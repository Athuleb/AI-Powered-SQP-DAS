"""Allow quality issues and documents to keep existing when a user is removed.

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-12

Development demo accounts are deleted without deleting the suppliers, issues or
documents they created. The user foreign keys become ON DELETE SET NULL, and
``created_by_id`` / ``uploaded_by_id`` become nullable so that delete is possible
when no other user remains to take ownership.

``downgrade`` restores NOT NULL. It fails if any of those columns is already null.
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def _user_fk_name(table: str, column: str) -> str | None:
    inspector = sa.inspect(op.get_bind())
    for foreign_key in inspector.get_foreign_keys(table):
        if foreign_key.get("constrained_columns") == [column] and foreign_key.get("referred_table") == "users":
            return foreign_key["name"]
    return None


def _replace_user_fk(table: str, column: str, *, nullable: bool | None, ondelete: str | None) -> None:
    name = _user_fk_name(table, column)
    if name:
        op.drop_constraint(name, table, type_="foreignkey")
    if nullable is not None:
        op.alter_column(table, column, existing_type=sa.Integer(), nullable=nullable)
    op.create_foreign_key(
        f"fk_{table}_{column}_users",
        table,
        "users",
        [column],
        ["id"],
        ondelete=ondelete,
    )


def upgrade() -> None:
    _replace_user_fk("quality_issues", "assigned_engineer_id", nullable=True, ondelete="SET NULL")
    _replace_user_fk("quality_issues", "created_by_id", nullable=True, ondelete="SET NULL")
    _replace_user_fk("quality_issues", "updated_by_id", nullable=True, ondelete="SET NULL")
    _replace_user_fk("documents", "uploaded_by_id", nullable=True, ondelete="SET NULL")


def downgrade() -> None:
    _replace_user_fk("documents", "uploaded_by_id", nullable=False, ondelete=None)
    _replace_user_fk("quality_issues", "updated_by_id", nullable=True, ondelete=None)
    _replace_user_fk("quality_issues", "created_by_id", nullable=False, ondelete=None)
    _replace_user_fk("quality_issues", "assigned_engineer_id", nullable=True, ondelete=None)
