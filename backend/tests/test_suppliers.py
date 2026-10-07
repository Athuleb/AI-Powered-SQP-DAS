from app.models.enums import IssueStatus, Role
from tests.factories import auth, make_issue, make_supplier, make_user


def test_manager_creates_supplier_with_generated_code(client, db):
    manager = make_user(db, Role.QUALITY_MANAGER)
    headers = auth(manager)
    first = client.post(
        "/api/suppliers",
        json={"name": "Alpha Forgings", "city": "Pune", "state": "Maharashtra", "email": "Sales@Alpha.example", "qualityRating": 88},
        headers=headers,
    )
    assert first.status_code == 201
    body = first.json()
    assert body["supplierCode"] == "SUP-001" and body["status"] == "ACTIVE"
    assert body["location"] == "Pune, Maharashtra" and body["email"] == "sales@alpha.example"
    assert body["totalIssues"] == 0 and body["openIssues"] == 0

    second = client.post("/api/suppliers", json={"name": "Beta Castings"}, headers=headers)
    assert second.json()["supplierCode"] == "SUP-002"


def test_supplier_code_is_unique_and_normalised(client, db):
    manager = make_user(db, Role.QUALITY_MANAGER)
    headers = auth(manager)
    assert client.post("/api/suppliers", json={"name": "A", "supplierCode": "sup-100"}, headers=headers).json()["supplierCode"] == "SUP-100"
    duplicate = client.post("/api/suppliers", json={"name": "B", "supplierCode": "SUP-100"}, headers=headers)
    assert duplicate.status_code == 409 and "SUP-100" in duplicate.json()["detail"]
    other = client.post("/api/suppliers", json={"name": "C"}, headers=headers).json()
    assert client.put(f"/api/suppliers/{other['id']}", json={"supplierCode": "sup-100"}, headers=headers).status_code == 409


def test_create_supplier_validation(client, db):
    headers = auth(make_user(db, Role.ADMIN))
    assert client.post("/api/suppliers", json={}, headers=headers).status_code == 422
    assert client.post("/api/suppliers", json={"name": "  "}, headers=headers).status_code == 422
    assert client.post("/api/suppliers", json={"name": "X", "email": "nope"}, headers=headers).status_code == 422
    assert client.post("/api/suppliers", json={"name": "X", "status": "BANKRUPT"}, headers=headers).status_code == 422
    assert client.post("/api/suppliers", json={"name": "X", "qualityRating": 101}, headers=headers).status_code == 422
    assert client.post("/api/suppliers", json={"name": "X", "qualityRating": -1}, headers=headers).status_code == 422


def test_list_and_get_supplier_with_issue_counts(client, db):
    manager = make_user(db, Role.QUALITY_MANAGER)
    supplier = make_supplier(db, name="Counted Co")
    quiet = make_supplier(db, name="Quiet Co")
    make_issue(db, supplier, manager, status=IssueStatus.OPEN.value)
    make_issue(db, supplier, manager, status=IssueStatus.CONTAINMENT.value)
    make_issue(db, supplier, manager, status=IssueStatus.CLOSED.value)
    make_issue(db, supplier, manager, status=IssueStatus.REJECTED.value)
    headers = auth(manager)

    listed = {s["name"]: s for s in client.get("/api/suppliers", headers=headers).json()}
    assert listed["Counted Co"]["totalIssues"] == 4
    assert listed["Counted Co"]["openIssues"] == 2  # OPEN + CONTAINMENT; CLOSED / REJECTED are resolved
    assert listed["Counted Co"]["closedIssues"] == 2
    assert listed["Quiet Co"]["totalIssues"] == 0

    detail = client.get(f"/api/suppliers/{supplier.id}", headers=headers).json()
    assert detail["totalIssues"] == 4 and len(detail["recentIssues"]) == 4
    assert detail["recentIssues"][0]["supplierName"] == "Counted Co"
    assert client.get(f"/api/suppliers/{quiet.id}", headers=headers).json()["recentIssues"] == []
    assert client.get("/api/suppliers/99999", headers=headers).status_code == 404


def test_detail_limits_recent_issues_to_five(client, db):
    manager = make_user(db, Role.QUALITY_MANAGER)
    supplier = make_supplier(db)
    for _ in range(7):
        make_issue(db, supplier, manager)
    detail = client.get(f"/api/suppliers/{supplier.id}", headers=auth(manager)).json()
    assert detail["totalIssues"] == 7 and len(detail["recentIssues"]) == 5


def test_search_and_status_filter(client, db):
    engineer = make_user(db, Role.QUALITY_ENGINEER)
    make_supplier(db, name="Precision Castings", supplier_code="SUP-A1", city="Coimbatore")
    make_supplier(db, name="Quick Forge", supplier_code="SUP-B2", status="SUSPENDED")
    headers = auth(engineer)
    names = lambda url: sorted(s["name"] for s in client.get(url, headers=headers).json())  # noqa: E731
    assert names("/api/suppliers?search=precision") == ["Precision Castings"]
    assert names("/api/suppliers?search=sup-b2") == ["Quick Forge"]
    assert names("/api/suppliers?search=coimbatore") == ["Precision Castings"]
    assert names("/api/suppliers?status=SUSPENDED") == ["Quick Forge"]
    assert client.get("/api/suppliers?status=NOPE", headers=headers).status_code == 422
    assert names("/api/suppliers?search=%25") == []


def test_update_supplier_is_partial_and_can_clear_optional_fields(client, db):
    manager = make_user(db, Role.QUALITY_MANAGER)
    supplier = make_supplier(db, name="Old Name", phone="111", city="Kochi")
    headers = auth(manager)
    response = client.put(f"/api/suppliers/{supplier.id}", json={"name": "New Name", "phone": None, "qualityRating": 70}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "New Name" and body["phone"] is None and body["qualityRating"] == 70
    assert body["city"] == "Kochi"  # untouched
    assert client.put(f"/api/suppliers/{supplier.id}", json={"name": None}, headers=headers).status_code == 422
    assert client.put("/api/suppliers/99999", json={"name": "x"}, headers=headers).status_code == 404


def test_status_change_deactivates_without_deleting(client, db):
    manager = make_user(db, Role.QUALITY_MANAGER)
    supplier = make_supplier(db)
    headers = auth(manager)
    response = client.patch(f"/api/suppliers/{supplier.id}/status", json={"status": "SUSPENDED"}, headers=headers)
    assert response.status_code == 200 and response.json()["status"] == "SUSPENDED"
    assert client.get(f"/api/suppliers/{supplier.id}", headers=headers).status_code == 200  # still there
    assert client.patch(f"/api/suppliers/{supplier.id}/status", json={"status": "GONE"}, headers=headers).status_code == 422
    assert client.patch("/api/suppliers/99999/status", json={"status": "INACTIVE"}, headers=headers).status_code == 404
    assert client.delete(f"/api/suppliers/{supplier.id}", headers=headers).status_code == 405  # no hard delete


def test_supplier_user_sees_only_their_own_supplier(client, db):
    own = make_supplier(db, name="Own Co")
    other = make_supplier(db, name="Other Co")
    user = make_user(db, Role.SUPPLIER_USER, supplier=own)
    headers = auth(user)

    assert [s["name"] for s in client.get("/api/suppliers", headers=headers).json()] == ["Own Co"]
    assert client.get(f"/api/suppliers/{own.id}", headers=headers).status_code == 200
    hidden = client.get(f"/api/suppliers/{other.id}", headers=headers)
    assert hidden.status_code == 404  # indistinguishable from a non-existent supplier
    assert client.get("/api/suppliers?search=other", headers=headers).json() == []
