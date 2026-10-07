from sqlalchemy.exc import OperationalError

from app.database.connection import get_db
from app.main import app
from app.models.enums import Role
from tests.factories import auth, make_user


def test_validation_errors_have_a_consistent_shape(client, db):
    admin = make_user(db, Role.ADMIN)
    response = client.post("/api/suppliers", json={"name": ""}, headers=auth(admin))
    assert response.status_code == 422
    body = response.json()
    assert isinstance(body["detail"], str) and body["errors"][0]["field"] == "name"


def test_unknown_route_and_method(client):
    assert client.get("/api/nope").status_code == 404
    assert client.delete("/api/health").status_code == 405


def test_errors_never_leak_internals(client, db):
    admin = make_user(db, Role.ADMIN)
    response = client.get("/api/users/not-a-number", headers=auth(admin))
    assert response.status_code == 422
    assert "Traceback" not in response.text and "sqlalchemy" not in response.text.lower()


def test_database_outage_returns_503_without_details(db):
    from fastapi.testclient import TestClient

    user = make_user(db, Role.ADMIN)
    headers = auth(user)

    def broken_db():
        raise OperationalError("SELECT 1", {}, Exception('connection to server at "10.0.0.5" failed'))
        yield  # pragma: no cover

    app.dependency_overrides[get_db] = broken_db
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/dashboard", headers=headers)
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json() == {"detail": "The database is unavailable. Please try again shortly."}


def test_unexpected_exceptions_become_generic_500(db):
    from fastapi.testclient import TestClient

    def exploding_db():
        raise RuntimeError("secret internal detail")
        yield  # pragma: no cover

    app.dependency_overrides[get_db] = exploding_db
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/dashboard", headers={"Authorization": "Bearer x"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}
    assert "secret" not in response.text


def test_openapi_documents_security_and_all_endpoints(client):
    schema = client.get("/openapi.json").json()
    assert "OAuth2PasswordBearer" in schema["components"]["securitySchemes"]
    paths = schema["paths"]
    expected = [
        ("post", "/api/auth/register"), ("post", "/api/auth/login"), ("get", "/api/auth/me"),
        ("get", "/api/users"), ("post", "/api/users"), ("get", "/api/users/{user_id}"),
        ("put", "/api/users/{user_id}"), ("patch", "/api/users/{user_id}/status"),
        ("get", "/api/suppliers"), ("post", "/api/suppliers"), ("get", "/api/suppliers/{supplier_id}"),
        ("put", "/api/suppliers/{supplier_id}"), ("patch", "/api/suppliers/{supplier_id}/status"),
        ("get", "/api/quality-issues"), ("post", "/api/quality-issues"), ("get", "/api/quality-issues/{issue_id}"),
        ("put", "/api/quality-issues/{issue_id}"), ("patch", "/api/quality-issues/{issue_id}/status"),
        ("patch", "/api/quality-issues/{issue_id}/assign"), ("get", "/api/dashboard"), ("get", "/api/health"),
    ]
    for method, path in expected:
        assert method in paths.get(path, {}), f"{method.upper()} {path} missing from OpenAPI"
    protected = paths["/api/dashboard"]["get"]
    assert protected["security"] and "401" in protected["responses"]
    assert "security" not in paths["/api/auth/login"]["post"]
