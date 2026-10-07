"""Role matrix: who may call which endpoint at all (record-level rules are tested per resource)."""

import pytest

from app.models.enums import Role
from tests.factories import ISSUE_PAYLOAD, auth, make_issue, make_supplier, make_user

ADMIN, MANAGER, ENGINEER, SUPPLIER = (
    Role.ADMIN,
    Role.QUALITY_MANAGER,
    Role.QUALITY_ENGINEER,
    Role.SUPPLIER_USER,
)


@pytest.fixture
def world(db):
    supplier = make_supplier(db)
    other_supplier = make_supplier(db)
    users = {
        ADMIN: make_user(db, ADMIN),
        MANAGER: make_user(db, MANAGER),
        ENGINEER: make_user(db, ENGINEER),
        SUPPLIER: make_user(db, SUPPLIER, supplier=supplier),
    }
    issue = make_issue(db, supplier, users[MANAGER], assignee=users[ENGINEER])
    return {"users": users, "supplier": supplier, "other": other_supplier, "issue": issue}


def call(client, world, role, method, path, json=None):
    headers = auth(world["users"][role]) if role else {}
    return client.request(method, path, json=json, headers=headers)


# (method, path template, body, roles allowed). Placeholders: {s} supplier id, {i} issue id, {u} a user id.
ENDPOINTS = [
    ("GET", "/api/users", None, {ADMIN}),
    ("POST", "/api/users", "NEW_USER", {ADMIN}),
    ("GET", "/api/users/{u}", None, {ADMIN}),
    ("PUT", "/api/users/{u}", {"phone": "123"}, {ADMIN}),
    ("PATCH", "/api/users/{u}/status", {"isActive": True}, {ADMIN}),
    ("GET", "/api/suppliers", None, {ADMIN, MANAGER, ENGINEER, SUPPLIER}),
    ("POST", "/api/suppliers", {"name": "New Supplier"}, {ADMIN, MANAGER}),
    ("GET", "/api/suppliers/{s}", None, {ADMIN, MANAGER, ENGINEER, SUPPLIER}),
    ("PUT", "/api/suppliers/{s}", {"phone": "123"}, {ADMIN, MANAGER}),
    ("PATCH", "/api/suppliers/{s}/status", {"status": "INACTIVE"}, {ADMIN, MANAGER}),
    ("GET", "/api/quality-issues", None, {ADMIN, MANAGER, ENGINEER, SUPPLIER}),
    ("GET", "/api/quality-issues/{i}", None, {ADMIN, MANAGER, ENGINEER, SUPPLIER}),
    ("POST", "/api/quality-issues", "NEW_ISSUE", {ADMIN, MANAGER, ENGINEER}),
    ("PUT", "/api/quality-issues/{i}", {"title": "Edited"}, {ADMIN, MANAGER, ENGINEER}),  # engineer: assigned to them
    ("PATCH", "/api/quality-issues/{i}/status", {"status": "UNDER_REVIEW"}, {ADMIN, MANAGER, ENGINEER}),
    ("PATCH", "/api/quality-issues/{i}/assign", {"assignedEngineerId": None}, {ADMIN, MANAGER}),
    ("GET", "/api/quality-issues/assignees", None, {ADMIN, MANAGER}),
    ("GET", "/api/dashboard", None, {ADMIN, MANAGER, ENGINEER, SUPPLIER}),
    ("GET", "/api/auth/me", None, {ADMIN, MANAGER, ENGINEER, SUPPLIER}),
]


@pytest.mark.parametrize("method,path,body,allowed", ENDPOINTS, ids=[f"{m} {p}" for m, p, *_ in ENDPOINTS])
def test_role_matrix(client, db, world, method, path, body, allowed):
    for role in (ADMIN, MANAGER, ENGINEER, SUPPLIER):
        supplier_id = world["supplier"].id
        url = path.format(s=supplier_id, i=world["issue"].id, u=world["users"][ENGINEER].id)
        payload = body
        if body == "NEW_USER":
            payload = {"fullName": "Created", "email": f"c-{role.value.lower()}@test.example", "password": "Password123", "role": "QUALITY_ENGINEER"}
        elif body == "NEW_ISSUE":
            payload = {**ISSUE_PAYLOAD, "supplierId": supplier_id}
        status = call(client, world, role, method, url, payload).status_code
        if role in allowed:
            # Earlier roles in this loop may have changed state (e.g. issue status), so a
            # business-rule 409 is fine here; success paths are asserted in the resource tests.
            assert status not in (401, 403), f"{role} should be allowed on {method} {url}, got {status}"
        else:
            assert status == 403, f"{role} should be forbidden on {method} {url}, got {status}"


@pytest.mark.parametrize("method,path,body,allowed", ENDPOINTS, ids=[f"{m} {p}" for m, p, *_ in ENDPOINTS])
def test_every_endpoint_requires_authentication(client, world, method, path, body, allowed):
    url = path.format(s=world["supplier"].id, i=world["issue"].id, u=world["users"][ENGINEER].id)
    payload = body if isinstance(body, dict) else ({} if body else None)
    assert client.request(method, url, json=payload).status_code == 401


def test_other_engineer_cannot_edit_or_change_status_of_unassigned_issue(client, db, world):
    stranger = make_user(db, ENGINEER)
    issue_id = world["issue"].id
    headers = auth(stranger)
    assert client.put(f"/api/quality-issues/{issue_id}", json={"title": "x"}, headers=headers).status_code == 403
    assert client.patch(f"/api/quality-issues/{issue_id}/status", json={"status": "UNDER_REVIEW"}, headers=headers).status_code == 403
    assert client.get(f"/api/quality-issues/{issue_id}", headers=headers).status_code == 200  # but may view
