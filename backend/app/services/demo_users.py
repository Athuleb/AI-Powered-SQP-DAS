"""Delete the old development login accounts without touching business records.

Development and test only. Production is refused. Suppliers, quality issues and
documents are kept. User references on those rows are cleared first so the
foreign keys stay valid.
"""

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.document import Document
from app.models.enums import Role
from app.models.quality_issue import QualityIssue
from app.models.user import User
from app.services.seed import DEMO_USER_EMAILS


class DemoUserResetError(Exception):
    pass


def reset_demo_users(db: Session, *, confirm: bool) -> dict[str, object]:
    if settings.is_production:
        raise DemoUserResetError("Refusing to delete users when ENVIRONMENT=production.")
    if not confirm:
        raise DemoUserResetError(
            "Pass confirm=True (the CLI flag --confirm) to delete development demo user accounts."
        )

    demo_users = list(db.scalars(select(User).where(User.email.in_(DEMO_USER_EMAILS))).all())
    preserved_admins = list(
        db.scalars(
            select(User.email)
            .where(User.role == Role.ADMIN.value, User.email.notin_(DEMO_USER_EMAILS))
            .order_by(User.email)
        ).all()
    )
    if not demo_users:
        return {
            "deleted_emails": [],
            "preserved_admin_emails": preserved_admins,
            "issues_detached": 0,
            "documents_detached": 0,
        }

    ids = [user.id for user in demo_users]
    deleted_emails = sorted(user.email for user in demo_users)

    issue_ids = set()
    for column in (
        QualityIssue.created_by_id,
        QualityIssue.assigned_engineer_id,
        QualityIssue.updated_by_id,
    ):
        matched = db.scalars(select(QualityIssue.id).where(column.in_(ids))).all()
        issue_ids.update(matched)
        db.execute(update(QualityIssue).where(column.in_(ids)).values({column: None}))

    document_ids = db.scalars(select(Document.id).where(Document.uploaded_by_id.in_(ids))).all()
    db.execute(update(Document).where(Document.uploaded_by_id.in_(ids)).values(uploaded_by_id=None))
    db.execute(delete(User).where(User.id.in_(ids)))
    db.commit()

    return {
        "deleted_emails": deleted_emails,
        "preserved_admin_emails": preserved_admins,
        "issues_detached": len(issue_ids),
        "documents_detached": len(document_ids),
    }
