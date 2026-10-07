from app.models.enums import Role
from tests.factories import PASSWORD, auth, make_supplier, make_user

NEW_USER = {
    "fullName": "Created Engineer",
    "email": "created@test.example",
    "password": "Password123",
    "role": "QUALITY_ENGINEER",
    "companyName": "Test Co",
}


def test_admin_creates_user_with_any_role_and_hashes_password(client, db):
    admin = make_user(db, Role.ADMIN)
    response = client.post("/api/users", json={**NEW_USER, "role": "QUALITY_MANAGER"}, headers=auth(admin))
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "QUALITY_MANAGER" and body["isActive"] is True
    assert "password" not in body and "passwordHash" not in body
    # The created user can sign in with the password the admin chose.
    login = client.post("/api/auth/login", json={"email": NEW_USER["email"], "password": NEW_USER["password"]})
    assert login.status_code == 200


def test_create_user_validation_and_duplicates(client, db):
    admin = make_user(db, Role.ADMIN)
    headers = auth(admin)
    assert client.post("/api/users", json=NEW_USER, headers=headers).status_code == 201
    assert client.post("/api/users", json=NEW_USER, headers=headers).status_code == 409
    assert client.post("/api/users", json={**NEW_USER, "email": "x@test.example", "role": "BOSS"}, headers=headers).status_code == 422
    assert client.post("/api/users", json={**NEW_USER, "email": "y@test.example", "password": "short"}, headers=headers).status_code == 422
    missing = {k: v for k, v in NEW_USER.items() if k != "password"}
    assert client.post("/api/users", json={**missing, "email": "z@test.example"}, headers=headers).status_code == 422


def test_supplier_user_must_be_linked_to_existing_supplier(client, db):
    admin = make_user(db, Role.ADMIN)
    headers = auth(admin)
    payload = {**NEW_USER, "role": "SUPPLIER_USER"}
    assert client.post("/api/users", json=payload, headers=headers).status_code == 422  # no supplier
    assert client.post("/api/users", json={**payload, "supplierId": 9999}, headers=headers).status_code == 400
    supplier = make_supplier(db)
    ok = client.post("/api/users", json={**payload, "supplierId": supplier.id}, headers=headers)
    assert ok.status_code == 201 and ok.json()["supplierName"] == supplier.name
    # Internal roles must not carry a supplier link.
    bad = client.post("/api/users", json={**NEW_USER, "email": "b@test.example", "supplierId": supplier.id}, headers=headers)
    assert bad.status_code == 422


def test_list_get_search_and_filter_users(client, db):
    admin = make_user(db, Role.ADMIN, full_name="Alice Admin")
    make_user(db, Role.QUALITY_ENGINEER, full_name="Bob Builder", email="bob@test.example")
    inactive = make_user(db, Role.QUALITY_ENGINEER, full_name="Carol Inactive", is_active=False)
    headers = auth(admin)

    assert len(client.get("/api/users", headers=headers).json()) == 3
    assert [u["fullName"] for u in client.get("/api/users?search=bob", headers=headers).json()] == ["Bob Builder"]
    assert len(client.get("/api/users?role=ADMIN", headers=headers).json()) == 1
    assert [u["id"] for u in client.get("/api/users?is_active=false", headers=headers).json()] == [inactive.id]
    assert client.get("/api/users?search=%25", headers=headers).json() == []  # '%' is literal, not a wildcard
    assert client.get(f"/api/users/{inactive.id}", headers=headers).json()["email"] == inactive.email
    assert client.get("/api/users/99999", headers=headers).status_code == 404


def test_admin_updates_user_role_and_details(client, db):
    admin = make_user(db, Role.ADMIN)
    engineer = make_user(db, Role.QUALITY_ENGINEER)
    headers = auth(admin)
    response = client.put(
        f"/api/users/{engineer.id}",
        json={"fullName": "Renamed", "role": "QUALITY_MANAGER", "phone": "555-0100"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["role"] == "QUALITY_MANAGER" and response.json()["fullName"] == "Renamed"
    # Untouched fields are preserved.
    assert response.json()["email"] == engineer.email


def test_update_password_rehashes_and_old_password_stops_working(client, db):
    admin = make_user(db, Role.ADMIN)
    engineer = make_user(db, Role.QUALITY_ENGINEER)
    client.put(f"/api/users/{engineer.id}", json={"password": "BrandNew456"}, headers=auth(admin))
    old = client.post("/api/auth/login", json={"email": engineer.email, "password": PASSWORD})
    new = client.post("/api/auth/login", json={"email": engineer.email, "password": "BrandNew456"})
    assert old.status_code == 401 and new.status_code == 200


def test_update_rejects_duplicate_email_and_null_required_fields(client, db):
    admin = make_user(db, Role.ADMIN)
    other = make_user(db, Role.QUALITY_ENGINEER)
    target = make_user(db, Role.QUALITY_ENGINEER)
    headers = auth(admin)
    assert client.put(f"/api/users/{target.id}", json={"email": other.email}, headers=headers).status_code == 409
    assert client.put(f"/api/users/{target.id}", json={"fullName": None}, headers=headers).status_code == 422
    assert client.put(f"/api/users/{target.id}", json={"companyName": None}, headers=headers).status_code == 200


def test_unlinked_supplier_user_can_still_be_edited_but_not_made_supplier_user_without_link(client, db):
    admin = make_user(db, Role.ADMIN)
    registered = client.post("/api/auth/register", json={"fullName": "Reg", "email": "reg@test.example", "password": "password123"}).json()
    headers = auth(admin)
    assert client.put(f"/api/users/{registered['id']}", json={"phone": "1"}, headers=headers).status_code == 200
    supplier = make_supplier(db)
    linked = client.put(f"/api/users/{registered['id']}", json={"supplierId": supplier.id}, headers=headers)
    assert linked.status_code == 200 and linked.json()["supplierId"] == supplier.id
    promoted = client.put(f"/api/users/{registered['id']}", json={"role": "QUALITY_ENGINEER"}, headers=headers)
    assert promoted.status_code == 200 and promoted.json()["supplierId"] is None  # stale link dropped


def test_deactivate_and_reactivate_user(client, db):
    admin = make_user(db, Role.ADMIN)
    engineer = make_user(db, Role.QUALITY_ENGINEER)
    headers = auth(admin)

    off = client.patch(f"/api/users/{engineer.id}/status", json={"isActive": False}, headers=headers)
    assert off.status_code == 200 and off.json()["isActive"] is False
    assert client.post("/api/auth/login", json={"email": engineer.email, "password": PASSWORD}).status_code == 403
    assert client.get("/api/auth/me", headers=auth(engineer)).status_code == 401  # existing tokens die too

    on = client.patch(f"/api/users/{engineer.id}/status", json={"isActive": True}, headers=headers)
    assert on.json()["isActive"] is True
    assert client.post("/api/auth/login", json={"email": engineer.email, "password": PASSWORD}).status_code == 200


def test_admin_cannot_lock_themselves_out(client, db):
    admin = make_user(db, Role.ADMIN)
    headers = auth(admin)
    assert client.patch(f"/api/users/{admin.id}/status", json={"isActive": False}, headers=headers).status_code == 400
    assert client.put(f"/api/users/{admin.id}", json={"role": "QUALITY_ENGINEER"}, headers=headers).status_code == 400
    assert client.put(f"/api/users/{admin.id}", json={"phone": "1"}, headers=headers).status_code == 200


def test_user_responses_never_contain_secrets(client, db):
    admin = make_user(db, Role.ADMIN)
    make_user(db, Role.QUALITY_ENGINEER)
    text = client.get("/api/users", headers=auth(admin)).text.lower()
    assert "password" not in text and "$2b$" not in text and "hash" not in text
