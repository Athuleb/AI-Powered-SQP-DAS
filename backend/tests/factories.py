"""Helpers that create rows directly in the database and authenticate as them."""

from datetime import date, timedelta
from itertools import count

from app.core.security import create_access_token, hash_password
from app.models.enums import IssueSeverity, IssueStatus, Role, SupplierStatus
from app.models.quality_issue import QualityIssue
from app.models.supplier import Supplier
from app.models.user import User
from app.services.quality_issue_service import next_issue_number

PASSWORD = "Password123"
_counter = count(1)


def make_supplier(db, **overrides) -> Supplier:
    n = next(_counter)
    values = {
        "supplier_code": f"SUP-T{n:03d}",
        "name": f"Test Supplier {n}",
        "city": "Kochi",
        "state": "Kerala",
        "country": "India",
        "quality_rating": 90,
        "status": SupplierStatus.ACTIVE.value,
    }
    values.update(overrides)
    supplier = Supplier(**values)
    db.add(supplier)
    db.commit()
    return supplier


def make_user(db, role: Role = Role.QUALITY_ENGINEER, *, supplier=None, **overrides) -> User:
    n = next(_counter)
    values = {
        "full_name": f"{role.value.title()} {n}",
        "email": f"user{n}@test.example",
        "password_hash": hash_password(PASSWORD),
        "role": role.value,
        "company_name": "Test Co",
        "is_active": True,
        "supplier_id": supplier.id if supplier else None,
    }
    values.update(overrides)
    user = User(**values)
    db.add(user)
    db.commit()
    return user


def make_issue(db, supplier, creator, *, assignee=None, **overrides) -> QualityIssue:
    n = next(_counter)
    values = {
        "issue_number": next_issue_number(db),
        "supplier_id": supplier.id,
        "title": f"Issue title {n}",
        "description": "Dimension measured out of tolerance.",
        "part_number": f"PN-{n}",
        "part_name": "Bracket",
        "defect_type": "Dimension Out of Tolerance",
        "severity": IssueSeverity.MEDIUM.value,
        "status": IssueStatus.OPEN.value,
        "reported_date": date.today(),
        "due_date": date.today() + timedelta(days=14),
        "assigned_engineer_id": assignee.id if assignee else None,
        "created_by_id": creator.id,
    }
    values.update(overrides)
    issue = QualityIssue(**values)
    db.add(issue)
    db.commit()
    return issue


def auth(user: User) -> dict[str, str]:
    """Authorization header for `user` (token created directly, no login round trip)."""
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


ISSUE_PAYLOAD = {
    "title": "Hole diameter oversize",
    "description": "Hole measured 8.35 mm against 8.00 mm.",
    "partNumber": "VB-100",
    "partName": "Valve Body",
    "defectType": "Incorrect Hole Diameter",
    "severity": "HIGH",
}
