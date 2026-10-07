"""Phase 2 schema: users, suppliers, quality_issues.

Revision ID: 0001
Revises:
Create Date: 2026-10-07

Development databases created during Phase 1 already contain tables with these
names but a different (mock-data oriented) shape. To honour "never destroy
development data", this migration first *renames* any such tables to
`phase1_<name>` (together with their indexes and sequences) and then creates the
new schema. The archived tables are left untouched and can be dropped manually
once they are no longer needed. `downgrade` removes the Phase 2 tables and
restores the archived ones.
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

ARCHIVE_PREFIX = "phase1_"
TABLES = ("quality_issues", "suppliers", "users")


def _is_phase1_table(inspector: sa.Inspector, table: str) -> bool:
    """Phase 1 tables are recognisable by columns that no longer exist in Phase 2."""
    if not inspector.has_table(table):
        return False
    columns = {column["name"] for column in inspector.get_columns(table)}
    return not ({"password_hash", "supplier_code", "issue_number"} & columns)


def _rename_with_dependents(bind, old: str, new: str) -> None:
    op.execute(sa.text(f'ALTER TABLE "{old}" RENAME TO "{new}"'))
    sequence = f"{old}_id_seq"
    if bind.scalar(sa.text("SELECT to_regclass(:name)"), {"name": sequence}):
        op.execute(sa.text(f'ALTER SEQUENCE "{sequence}" RENAME TO "{new}_id_seq"'))
    index_names = bind.scalars(
        sa.text("SELECT indexname FROM pg_indexes WHERE schemaname = current_schema() AND tablename = :t"),
        {"t": new},
    ).all()
    for index_name in index_names:
        # Rename `<old>_...` / `ix_<old>_...` consistently with the table.
        if index_name.startswith("ix_"):
            target = f"ix_{new}_{index_name.removeprefix(f'ix_{old}_')}"
        else:
            target = f"{new}_{index_name.removeprefix(f'{old}_')}"
        op.execute(sa.text(f'ALTER INDEX "{index_name}" RENAME TO "{target}"'))


def _archive_phase1_tables() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table in TABLES:
        if _is_phase1_table(inspector, table):
            _rename_with_dependents(bind, table, f"{ARCHIVE_PREFIX}{table}")


def _restore_phase1_tables() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table in TABLES:
        archived = f"{ARCHIVE_PREFIX}{table}"
        if inspector.has_table(archived) and not inspector.has_table(table):
            _rename_with_dependents(bind, archived, table)


def upgrade() -> None:
    _archive_phase1_tables()

    op.create_table(
        "suppliers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("supplier_code", sa.String(20), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("company_name", sa.String(200)),
        sa.Column("contact_person", sa.String(120)),
        sa.Column("email", sa.String(255)),
        sa.Column("phone", sa.String(40)),
        sa.Column("address", sa.String(255)),
        sa.Column("city", sa.String(100)),
        sa.Column("state", sa.String(100)),
        sa.Column("country", sa.String(100)),
        sa.Column("quality_rating", sa.Integer()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quality_rating IS NULL OR quality_rating BETWEEN 0 AND 100", name="ck_suppliers_quality_rating_range"),
    )
    op.create_index("ix_suppliers_supplier_code", "suppliers", ["supplier_code"], unique=True)
    op.create_index("ix_suppliers_status", "suppliers", ["status"])

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("company_name", sa.String(160)),
        sa.Column("phone", sa.String(40)),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("last_login", sa.DateTime(timezone=True)),
        sa.Column("supplier_id", sa.Integer(), sa.ForeignKey("suppliers.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"])
    op.create_index("ix_users_supplier_id", "users", ["supplier_id"])

    op.execute(sa.schema.CreateSequence(sa.Sequence("issue_number_seq")))

    op.create_table(
        "quality_issues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("issue_number", sa.String(20), nullable=False),
        sa.Column("supplier_id", sa.Integer(), sa.ForeignKey("suppliers.id"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("part_number", sa.String(40), nullable=False),
        sa.Column("part_name", sa.String(160), nullable=False),
        sa.Column("drawing_number", sa.String(60)),
        sa.Column("material", sa.String(120)),
        sa.Column("defect_type", sa.String(160), nullable=False),
        sa.Column("quantity_inspected", sa.Integer()),
        sa.Column("quantity_affected", sa.Integer()),
        sa.Column("severity", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("reported_date", sa.Date(), nullable=False),
        sa.Column("due_date", sa.Date()),
        sa.Column("assigned_engineer_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_quality_issues_issue_number", "quality_issues", ["issue_number"], unique=True)
    op.create_index("ix_quality_issues_supplier_id", "quality_issues", ["supplier_id"])
    op.create_index("ix_quality_issues_severity", "quality_issues", ["severity"])
    op.create_index("ix_quality_issues_status", "quality_issues", ["status"])
    op.create_index("ix_quality_issues_assigned_engineer_id", "quality_issues", ["assigned_engineer_id"])


def downgrade() -> None:
    op.drop_table("quality_issues")
    op.execute(sa.schema.DropSequence(sa.Sequence("issue_number_seq")))
    op.drop_table("users")
    op.drop_table("suppliers")
    _restore_phase1_tables()
