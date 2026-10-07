"""Phase 3 schema: documents, document_extractions and the document number sequence.

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-07

Purely additive: it creates two tables and a sequence that reference `users`,
`suppliers` and `quality_issues`, and touches no existing table or row, so it can
be applied to a Phase 2 database that already holds data. `downgrade` removes only
what this revision created (uploaded files in storage are not touched).
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(sa.schema.CreateSequence(sa.Sequence("document_number_seq")))

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_number", sa.String(length=20), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("original_file_name", sa.String(length=255), nullable=False),
        sa.Column("file_type", sa.String(length=10), nullable=False),
        sa.Column("file_extension", sa.String(length=10), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(length=500), nullable=False),
        sa.Column("storage_provider", sa.String(length=20), nullable=False),
        sa.Column("document_category", sa.String(length=30), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("supplier_id", sa.Integer(), nullable=True),
        sa.Column("quality_issue_id", sa.Integer(), nullable=True),
        sa.Column("uploaded_by_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("processing_status", sa.String(length=12), nullable=False),
        sa.Column("processing_error", sa.String(length=500), nullable=True),
        sa.Column("processing_attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("parent_document_id", sa.Integer(), nullable=True),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["parent_document_id"], ["documents.id"]),
        sa.ForeignKeyConstraint(["quality_issue_id"], ["quality_issues.id"]),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index(op.f("ix_documents_checksum_sha256"), "documents", ["checksum_sha256"])
    op.create_index(op.f("ix_documents_document_category"), "documents", ["document_category"])
    op.create_index(op.f("ix_documents_document_number"), "documents", ["document_number"], unique=True)
    op.create_index(op.f("ix_documents_file_type"), "documents", ["file_type"])
    op.create_index(op.f("ix_documents_processing_status"), "documents", ["processing_status"])
    op.create_index(op.f("ix_documents_quality_issue_id"), "documents", ["quality_issue_id"])
    op.create_index(op.f("ix_documents_status"), "documents", ["status"])
    op.create_index(op.f("ix_documents_supplier_id"), "documents", ["supplier_id"])
    op.create_index(op.f("ix_documents_uploaded_at"), "documents", ["uploaded_at"])
    op.create_index(op.f("ix_documents_uploaded_by_id"), "documents", ["uploaded_by_id"])

    op.create_table(
        "document_extractions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("extraction_method", sa.String(length=40), nullable=True),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("structured_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("sheet_count", sa.Integer(), nullable=True),
        sa.Column("character_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("ocr_used", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("ocr_confidence", sa.Float(), nullable=True),
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processing_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processing_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_document_extractions_document_id"), "document_extractions", ["document_id"], unique=True
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_document_extractions_document_id"), table_name="document_extractions")
    op.drop_table("document_extractions")
    for column in (
        "uploaded_by_id",
        "uploaded_at",
        "supplier_id",
        "status",
        "quality_issue_id",
        "processing_status",
        "file_type",
        "document_number",
        "document_category",
        "checksum_sha256",
    ):
        op.drop_index(op.f(f"ix_documents_{column}"), table_name="documents")
    op.drop_table("documents")
    op.execute(sa.schema.DropSequence(sa.Sequence("document_number_seq")))
