from datetime import timedelta

import jwt
from sqlalchemy import select

from app.core.config import settings
from app.core.security import create_access_token
from app.models.enums import Role
from app.models.user import User
from tests.factories import PASSWORD, auth, make_user


def registration(**overrides):
    body = {
        "fullName": "Test User",
        "email": "new.user@test.example",
        "password": "password123",
        "confirmPassword": "password123",
        "role": "QUALITY_ENGINEER",
        "verificationCode": settings.PROTOTYPE_VERIFICATION_CODE,
    }
    body.update(overrides)
    return body


def login(client, email, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# --- registration ----------------------------------------------------------------


def test_register_creates_engineer_without_leaking_hash(client, db):
    response = client.post("/api/auth/register", json=registration())
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new.user@test.example"
    assert body["role"] == "QUALITY_ENGINEER" and body["supplierId"] is None
    assert "password" not in body and "passwordHash" not in body and "password_hash" not in body

    stored = db.scalars(select(User).where(User.email == "new.user@test.example")).one()
    assert stored.password_hash != "password123"
    assert stored.password_hash.startswith("$2")  # bcrypt


def test_registered_engineer_can_log_in_but_cannot_administer_users(client):
    client.post("/api/auth/register", json=registration())
    logged_in = login(client, "new.user@test.example", "password123")
    assert logged_in.status_code == 200
    assert logged_in.json()["user"]["role"] == "QUALITY_ENGINEER"
    headers = {"Authorization": f"Bearer {logged_in.json()['access_token']}"}
    assert client.get("/api/suppliers", headers=headers).status_code == 200
    assert client.get("/api/users", headers=headers).status_code == 403


def test_register_cannot_self_assign_admin_or_manager(client, db):
    for role in ("ADMIN", "QUALITY_MANAGER"):
        response = client.post(
            "/api/auth/register",
            json=registration(role=role, email=f"{role.lower()}@test.example"),
        )
        assert response.status_code == 403, role
    assert db.scalars(select(User)).first() is None  # nothing was created


def test_register_snake_case_body_with_admin_role_is_rejected(client, db):
    payload = {
        "full_name": "Test User",
        "email": "evil@test.example",
        "password": "password123",
        "confirm_password": "password123",
        "role": "ADMIN",
        "verification_code": settings.PROTOTYPE_VERIFICATION_CODE,
    }
    assert client.post("/api/auth/register", json=payload).status_code == 403
    assert db.scalars(select(User)).first() is None


def test_register_duplicate_email_is_conflict_case_insensitive(client):
    assert client.post("/api/auth/register", json=registration()).status_code == 201
    again = client.post("/api/auth/register", json=registration(email="NEW.User@Test.example"))
    assert again.status_code == 409


def test_register_validates_input(client):
    assert client.post("/api/auth/register", json=registration(email="not-an-email")).status_code == 422
    assert client.post("/api/auth/register", json=registration(password="short1")).status_code == 422
    assert client.post("/api/auth/register", json=registration(password="onlyletters")).status_code == 422
    assert client.post("/api/auth/register", json=registration(password="a1" * 40)).status_code == 422  # > 72 bytes
    assert client.post("/api/auth/register", json=registration(fullName="   ")).status_code == 422
    assert client.post("/api/auth/register", json={}).status_code == 422
    body = client.post("/api/auth/register", json=registration(password="short1")).json()
    assert "at least 8" in body["detail"] and body["errors"][0]["field"] == "password"


def test_register_can_be_disabled(client, monkeypatch):
    monkeypatch.setattr(settings, "ALLOW_PUBLIC_REGISTRATION", False)
    assert client.post("/api/auth/register", json=registration()).status_code == 403


# --- login -----------------------------------------------------------------------


def test_login_returns_token_and_user_and_updates_last_login(client, db):
    user = make_user(db, Role.QUALITY_ENGINEER)
    response = login(client, user.email)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer" and body["access_token"]
    assert body["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    assert body["user"]["id"] == user.id and body["user"]["role"] == "QUALITY_ENGINEER"
    assert "passwordHash" not in body["user"]

    payload = jwt.decode(body["access_token"], settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    assert payload["sub"] == str(user.id) and "exp" in payload

    db.refresh(user)
    assert user.last_login is not None


def test_login_email_is_case_insensitive(client, db):
    user = make_user(db)
    assert login(client, user.email.upper()).status_code == 200


def test_wrong_password_and_unknown_email_look_identical(client, db):
    user = make_user(db)
    wrong = login(client, user.email, "WrongPass999")
    unknown = login(client, "nobody@test.example")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "Incorrect email or password."}
    assert wrong.headers["www-authenticate"] == "Bearer"


def test_deactivated_user_cannot_log_in(client, db):
    user = make_user(db, is_active=False)
    response = login(client, user.email)
    assert response.status_code == 403
    assert "deactivated" in response.json()["detail"]


def test_login_validates_payload(client):
    assert client.post("/api/auth/login", json={"email": "bad", "password": "x"}).status_code == 422
    assert client.post("/api/auth/login", json={"email": "a@test.example"}).status_code == 422


def test_oauth2_form_login_used_by_swagger(client, db):
    user = make_user(db)
    response = client.post("/api/auth/token", data={"username": user.email, "password": PASSWORD})
    assert response.status_code == 200 and response.json()["access_token"]
    bad = client.post("/api/auth/token", data={"username": user.email, "password": "nope12345"})
    assert bad.status_code == 401


# --- tokens / current user -------------------------------------------------------


def test_me_returns_current_user(client, db):
    user = make_user(db, Role.QUALITY_MANAGER)
    response = client.get("/api/auth/me", headers=auth(user))
    assert response.status_code == 200
    assert response.json()["email"] == user.email and response.json()["role"] == "QUALITY_MANAGER"


def test_me_requires_a_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_garbage_token_is_rejected(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert response.status_code == 401 and response.json()["detail"] == "Invalid authentication token."


def test_expired_token_is_rejected_with_clear_message(client, db):
    user = make_user(db)
    token = create_access_token(user.id, expires_delta=timedelta(seconds=-5))
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert "expired" in response.json()["detail"].lower()


def test_token_signed_with_wrong_key_is_rejected(client, db):
    user = make_user(db)
    forged = jwt.encode({"sub": str(user.id), "exp": 9999999999, "type": "access"}, "x" * 40, algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_unsigned_alg_none_token_is_rejected(client, db):
    user = make_user(db)
    forged = jwt.encode({"sub": str(user.id), "exp": 9999999999, "type": "access"}, key=None, algorithm="none")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_token_without_expiry_or_wrong_type_is_rejected(client, db):
    user = make_user(db)
    key = settings.SECRET_KEY
    no_exp = jwt.encode({"sub": str(user.id), "type": "access"}, key, algorithm="HS256")
    wrong_type = jwt.encode({"sub": str(user.id), "exp": 9999999999, "type": "refresh"}, key, algorithm="HS256")
    for token in (no_exp, wrong_type):
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_of_deactivated_user_stops_working(client, db):
    user = make_user(db)
    headers = auth(user)
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    user.is_active = False
    db.commit()
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_role_comes_from_database_not_token(client, db):
    engineer = make_user(db, Role.QUALITY_ENGINEER)
    headers = auth(engineer)
    assert client.get("/api/users", headers=headers).status_code == 403
    engineer.role = Role.ADMIN.value
    db.commit()
    assert client.get("/api/users", headers=headers).status_code == 200  # promotion takes effect immediately


def test_health_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200 and response.json()["database"] == "connected"
