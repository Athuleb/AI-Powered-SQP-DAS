"""Public registration, the prototype verification code, demo-user reset and the first admin."""

import pytest
from sqlalchemy import func, select

from app.core.config import DEFAULT_PROTOTYPE_VERIFICATION_CODE, settings
from app.models.document import Document
from app.models.enums import Role, SupplierStatus
from app.models.quality_issue import QualityIssue
from app.models.supplier import Supplier
from app.models.user import User
from app.services.bootstrap_admin import BootstrapError, create_initial_admin
from app.services.demo_users import DemoUserResetError, reset_demo_users
from app.services.seed import DEMO_USER_EMAILS, SeedError, USERS, seed_demo_data
from tests.factories import PASSWORD, auth, make_issue, make_supplier, make_user


def registration(**overrides):
    body = {
        "fullName": "Test User",
        "email": "new.user@test.example",
        "password": "password123",
        "confirmPassword": "password123",
        "role": "QUALITY_ENGINEER",
        "verificationCode": "34567",
    }
    body.update(overrides)
    return body


def test_default_verification_code_is_the_prototype_value():
    assert DEFAULT_PROTOTYPE_VERIFICATION_CODE == "34567"
    assert settings.PROTOTYPE_VERIFICATION_CODE == "34567"


def test_registration_options_hide_the_code_and_admin(client, db):
    make_supplier(db, name="Open Works", supplier_code="SUP-OPEN")
    make_supplier(db, name="Closed Works", supplier_code="SUP-CLOSED", status=SupplierStatus.INACTIVE.value)
    response = client.get("/api/auth/registration-options")
    assert response.status_code == 200
    body = response.json()
    assert "34567" not in response.text
    assert "ADMIN" not in body["roles"]
    assert body["roles"] == ["QUALITY_ENGINEER", "SUPPLIER_USER"]
    assert body["managerRequiresApproval"] is True
    assert body["registrationEnabled"] is True
    assert [item["name"] for item in body["suppliers"]] == ["Open Works"]
    assert "email" not in body["suppliers"][0]
    assert "Prototype verification only" in body["notice"]


def test_registration_accepts_34567_and_rejects_any_other_code(client, db):
    created = client.post("/api/auth/register", json=registration())
    assert created.status_code == 201
    assert created.json()["role"] == "QUALITY_ENGINEER"

    rejected = client.post(
        "/api/auth/register",
        json=registration(email="other@test.example", verificationCode="00000"),
    )
    assert rejected.status_code == 422
    assert "incorrect" in rejected.text.lower()
    assert db.scalars(select(User).where(User.email == "other@test.example")).first() is None


def test_registration_rejects_password_confirmation_mismatch(client):
    response = client.post(
        "/api/auth/register",
        json=registration(confirmPassword="password999"),
    )
    assert response.status_code == 422
    assert "match" in response.text.lower()


def test_supplier_registration_requires_an_active_supplier(client, db):
    active = make_supplier(db, status=SupplierStatus.ACTIVE.value)
    inactive = make_supplier(db, status=SupplierStatus.INACTIVE.value)
    suspended = make_supplier(db, status=SupplierStatus.SUSPENDED.value)

    missing = client.post("/api/auth/register", json=registration(role="SUPPLIER_USER", email="s1@test.example"))
    assert missing.status_code == 422

    unknown = client.post(
        "/api/auth/register",
        json=registration(role="SUPPLIER_USER", email="s2@test.example", supplierId=99999),
    )
    assert unknown.status_code == 400

    for supplier, email in ((inactive, "s3@test.example"), (suspended, "s4@test.example")):
        response = client.post(
            "/api/auth/register",
            json=registration(role="SUPPLIER_USER", email=email, supplierId=supplier.id),
        )
        assert response.status_code == 400, email

    created = client.post(
        "/api/auth/register",
        json=registration(role="SUPPLIER_USER", email="s5@test.example", supplierId=active.id),
    )
    assert created.status_code == 201
    assert created.json()["role"] == "SUPPLIER_USER"
    assert created.json()["supplierId"] == active.id
    assert created.json()["supplierName"] == active.name


def test_supplier_user_cannot_read_another_suppliers_records(client, db):
    own = make_supplier(db)
    other = make_supplier(db)
    author = make_user(db, Role.QUALITY_ENGINEER)
    own_issue = make_issue(db, own, author)
    other_issue = make_issue(db, other, author)
    registered = client.post(
        "/api/auth/register",
        json=registration(role="SUPPLIER_USER", email="supplier.user@test.example", supplierId=own.id),
    )
    assert registered.status_code == 201
    token = client.post(
        "/api/auth/login",
        json={"email": "supplier.user@test.example", "password": "password123"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get(f"/api/suppliers/{own.id}", headers=headers).status_code == 200
    assert client.get(f"/api/suppliers/{other.id}", headers=headers).status_code == 404
    assert client.get(f"/api/quality-issues/{own_issue.id}", headers=headers).status_code == 200
    assert client.get(f"/api/quality-issues/{other_issue.id}", headers=headers).status_code == 404
    visible = client.get("/api/quality-issues", headers=headers).json()
    assert [item["id"] for item in visible["items"]] == [own_issue.id]


def test_manager_registration_stays_closed_unless_explicitly_enabled(client, monkeypatch):
    closed = client.post(
        "/api/auth/register",
        json=registration(role="QUALITY_MANAGER", email="manager@test.example"),
    )
    assert closed.status_code == 403
    assert "administrator approval" in closed.json()["detail"].lower()

    monkeypatch.setattr(settings, "ALLOW_PUBLIC_MANAGER_REGISTRATION", True)
    options = client.get("/api/auth/registration-options").json()
    assert "QUALITY_MANAGER" in options["roles"] and "ADMIN" not in options["roles"]
    opened = client.post(
        "/api/auth/register",
        json=registration(role="QUALITY_MANAGER", email="manager@test.example"),
    )
    assert opened.status_code == 201 and opened.json()["role"] == "QUALITY_MANAGER"


def test_ordinary_user_cannot_change_own_role_or_create_an_admin(client, db):
    engineer = make_user(db, Role.QUALITY_ENGINEER)
    manager = make_user(db, Role.QUALITY_MANAGER)
    headers = auth(engineer)
    changed = client.put(f"/api/users/{engineer.id}", json={"role": "ADMIN"}, headers=headers)
    assert changed.status_code == 403
    db.refresh(engineer)
    assert engineer.role == Role.QUALITY_ENGINEER.value

    created = client.post(
        "/api/users",
        json={
            "fullName": "Sneaky",
            "email": "sneaky@test.example",
            "password": "Password123",
            "role": "ADMIN",
        },
        headers=auth(manager),
    )
    assert created.status_code == 403
    assert db.scalars(select(User).where(User.email == "sneaky@test.example")).first() is None


def test_login_rejects_a_wrong_password_and_returns_the_role(client, db):
    user = make_user(db, Role.QUALITY_ENGINEER)
    wrong = client.post("/api/auth/login", json={"email": user.email, "password": "WrongPass999"})
    assert wrong.status_code == 401
    ok = client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD})
    assert ok.status_code == 200 and ok.json()["user"]["role"] == "QUALITY_ENGINEER"


def test_reset_removes_only_demo_users_and_seed_does_not_recreate_them(client, db):
    demo_ids = []
    for email, full_name, role, *_rest in USERS:
        user = make_user(db, role, email=email, full_name=full_name)
        demo_ids.append(user.id)
    keeper = make_user(db, Role.ADMIN, email="real.admin@college.example", full_name="Real Admin")
    supplier = make_supplier(db, supplier_code="SUP-KEEP", name="Kept Supplier")
    issue = make_issue(db, supplier, creator=db.get(User, demo_ids[0]), assignee=db.get(User, demo_ids[2]))
    document = Document(
        document_number="DOC-KEEP",
        file_name="note.pdf",
        original_file_name="note.pdf",
        file_type="PDF",
        file_extension="pdf",
        mime_type="application/pdf",
        file_size=12,
        checksum_sha256="ab" * 32,
        storage_key="documents/test/note.pdf",
        storage_provider="local",
        document_category="OTHER",
        supplier_id=supplier.id,
        uploaded_by_id=demo_ids[0],
        status="ACTIVE",
        processing_status="COMPLETED",
    )
    db.add(document)
    db.commit()

    with pytest.raises(DemoUserResetError):
        reset_demo_users(db, confirm=False)
    assert db.get(User, demo_ids[0]) is not None

    result = reset_demo_users(db, confirm=True)
    assert set(result["deleted_emails"]) == set(DEMO_USER_EMAILS)
    assert result["preserved_admin_emails"] == ["real.admin@college.example"]
    assert db.scalars(select(User).where(User.email.in_(DEMO_USER_EMAILS))).first() is None
    assert db.get(User, keeper.id).email == "real.admin@college.example"
    assert db.get(Supplier, supplier.id).name == "Kept Supplier"
    db.refresh(issue)
    db.refresh(document)
    assert issue.created_by_id is None and issue.assigned_engineer_id is None
    assert document.uploaded_by_id is None and document.supplier_id == supplier.id

    for email in DEMO_USER_EMAILS:
        assert client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code == 401
    assert client.post(
        "/api/auth/login", json={"email": keeper.email, "password": PASSWORD}
    ).status_code == 200

    seeded = seed_demo_data(db)
    assert seeded["users"] == 0
    assert db.scalars(select(User).where(User.email.in_(DEMO_USER_EMAILS))).first() is None
    assert db.scalar(select(func.count()).select_from(QualityIssue)) == 1


def test_seed_creates_suppliers_and_issues_without_demo_users(db):
    first = seed_demo_data(db)
    assert first["users"] == 0 and first["suppliers"] == 8 and first["issues_pending_user"] == 1
    assert db.scalars(select(User).where(User.email.in_(DEMO_USER_EMAILS))).first() is None
    assert db.scalar(select(func.count()).select_from(QualityIssue)) == 0

    make_user(db, Role.ADMIN, email="owner@college.example")
    second = seed_demo_data(db)
    assert second["suppliers"] == 0 and second["quality_issues"] == 13 and second["users"] == 0
    assert db.scalar(select(func.count()).select_from(QualityIssue)) == 13
    third = seed_demo_data(db)
    assert third["quality_issues"] == 0
    assert db.scalars(select(User).where(User.email.in_(DEMO_USER_EMAILS))).first() is None


def test_seed_reset_flag_does_not_delete_rows(db):
    user = make_user(db)
    supplier = make_supplier(db)
    with pytest.raises(SeedError):
        seed_demo_data(db, reset=True)
    assert db.get(User, user.id) is not None
    assert db.get(Supplier, supplier.id) is not None


def test_reset_and_bootstrap_refuse_production(db, monkeypatch):
    user = make_user(db, email="admin@orionauto.example", role=Role.ADMIN)
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with pytest.raises(DemoUserResetError):
        reset_demo_users(db, confirm=True)
    with pytest.raises(SeedError):
        seed_demo_data(db)
    with pytest.raises(BootstrapError):
        create_initial_admin(
            db,
            email="new@college.example",
            full_name="New Admin",
            password="Password123",
            secret="secret",
        )
    assert db.get(User, user.id) is not None


def test_bootstrap_creates_only_the_first_admin(db, monkeypatch):
    monkeypatch.setattr(settings, "INITIAL_ADMIN_SECRET", "college-setup-secret")
    with pytest.raises(BootstrapError):
        create_initial_admin(
            db,
            email="admin@college.example",
            full_name="College Admin",
            password="Password123",
            secret="wrong-secret",
        )
    user = create_initial_admin(
        db,
        email="Admin@College.example",
        full_name="College Admin",
        password="Password123",
        secret="college-setup-secret",
    )
    assert user.role == Role.ADMIN.value and user.email == "admin@college.example"
    with pytest.raises(BootstrapError):
        create_initial_admin(
            db,
            email="second@college.example",
            full_name="Second",
            password="Password123",
            secret="college-setup-secret",
        )
