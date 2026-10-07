from datetime import date, timedelta

import pytest

from app.models.enums import IssueSeverity, IssueStatus, Role
from tests.factories import ISSUE_PAYLOAD, auth, make_issue, make_supplier, make_user


@pytest.fixture
def staff(db):
    return {
        "admin": make_user(db, Role.ADMIN),
        "manager": make_user(db, Role.QUALITY_MANAGER),
        "engineer": make_user(db, Role.QUALITY_ENGINEER, full_name="Eng One"),
        "other_engineer": make_user(db, Role.QUALITY_ENGINEER, full_name="Eng Two"),
    }


# --- create ----------------------------------------------------------------------


def test_engineer_creates_issue_assigned_to_self_with_server_generated_number(client, db, staff):
    supplier = make_supplier(db, name="Acme")
    headers = auth(staff["engineer"])
    response = client.post("/api/quality-issues", json={**ISSUE_PAYLOAD, "supplierId": supplier.id}, headers=headers)
    assert response.status_code == 201
    body = response.json()
    assert body["issueNumber"] == f"QIR-{date.today().year}-001"
    assert body["status"] == "OPEN" and body["severity"] == "HIGH"
    assert body["assignedEngineerId"] == staff["engineer"].id and body["assignedEngineerName"] == "Eng One"
    assert body["createdById"] == staff["engineer"].id and body["supplierName"] == "Acme"
    assert body["reportedDate"] == date.today().isoformat()
    assert body["permissions"] == {"canEdit": True, "canChangeStatus": True, "canAssign": False}

    second = client.post("/api/quality-issues", json={**ISSUE_PAYLOAD, "supplierId": supplier.id}, headers=headers)
    assert second.json()["issueNumber"].endswith("-002")  # numbers never repeat


def test_engineer_cannot_create_issue_for_someone_else(client, db, staff):
    supplier = make_supplier(db)
    payload = {**ISSUE_PAYLOAD, "supplierId": supplier.id, "assignedEngineerId": staff["other_engineer"].id}
    assert client.post("/api/quality-issues", json=payload, headers=auth(staff["engineer"])).status_code == 403


def test_manager_creates_and_assigns_in_one_step(client, db, staff):
    supplier = make_supplier(db)
    payload = {**ISSUE_PAYLOAD, "supplierId": supplier.id, "assignedEngineerId": staff["engineer"].id, "dueDate": (date.today() + timedelta(days=7)).isoformat()}
    body = client.post("/api/quality-issues", json=payload, headers=auth(staff["manager"])).json()
    assert body["assignedEngineerId"] == staff["engineer"].id
    assert body["createdByName"] == staff["manager"].full_name
    assert body["permissions"]["canAssign"] is True and body["allowedStatuses"] == ["UNDER_REVIEW", "REJECTED"]


def test_manager_can_create_unassigned_issue(client, db, staff):
    supplier = make_supplier(db)
    body = client.post("/api/quality-issues", json={**ISSUE_PAYLOAD, "supplierId": supplier.id}, headers=auth(staff["manager"])).json()
    assert body["assignedEngineerId"] is None and body["assignedEngineerName"] is None


def test_create_validation(client, db, staff):
    supplier = make_supplier(db)
    headers = auth(staff["manager"])
    base = {**ISSUE_PAYLOAD, "supplierId": supplier.id}
    post = lambda **changes: client.post("/api/quality-issues", json={**base, **changes}, headers=headers)  # noqa: E731

    assert post(severity="URGENT").status_code == 422
    assert post(title="   ").status_code == 422
    assert post(description="").status_code == 422
    assert post(supplierId=99999).status_code == 400
    assert post(assignedEngineerId=99999).status_code == 400
    assert post(assignedEngineerId=staff["manager"].id).status_code == 400  # only engineers can be assignees
    assert post(quantityInspected=10, quantityAffected=11).status_code == 422
    assert post(quantityInspected=-1).status_code == 422
    assert post(reportedDate="2026-10-10", dueDate="2026-10-01").status_code == 422
    assert post(status="CLOSED").status_code == 201  # unknown fields are ignored: new issues are always OPEN
    assert client.post("/api/quality-issues", json={k: v for k, v in base.items() if k != "supplierId"}, headers=headers).status_code == 422


def test_inactive_engineer_cannot_be_assignee(client, db, staff):
    supplier = make_supplier(db)
    gone = make_user(db, Role.QUALITY_ENGINEER, is_active=False)
    payload = {**ISSUE_PAYLOAD, "supplierId": supplier.id, "assignedEngineerId": gone.id}
    assert client.post("/api/quality-issues", json=payload, headers=auth(staff["manager"])).status_code == 400


def test_supplier_user_cannot_create_issues(client, db):
    supplier = make_supplier(db)
    user = make_user(db, Role.SUPPLIER_USER, supplier=supplier)
    response = client.post("/api/quality-issues", json={**ISSUE_PAYLOAD, "supplierId": supplier.id}, headers=auth(user))
    assert response.status_code == 403


# --- read / list -----------------------------------------------------------------


def test_get_issue_returns_details_and_permissions_per_role(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"], assignee=staff["engineer"], status=IssueStatus.UNDER_REVIEW.value)
    url = f"/api/quality-issues/{issue.id}"

    mine = client.get(url, headers=auth(staff["engineer"])).json()
    assert mine["permissions"] == {"canEdit": True, "canChangeStatus": True, "canAssign": False}
    assert mine["allowedStatuses"] == ["CONTAINMENT", "CORRECTIVE_ACTION", "REJECTED", "OPEN"]

    theirs = client.get(url, headers=auth(staff["other_engineer"])).json()
    assert theirs["permissions"] == {"canEdit": False, "canChangeStatus": False, "canAssign": False}
    assert theirs["allowedStatuses"] == []

    boss = client.get(url, headers=auth(staff["admin"])).json()
    assert boss["permissions"] == {"canEdit": True, "canChangeStatus": True, "canAssign": True}
    assert client.get("/api/quality-issues/99999", headers=auth(staff["admin"])).status_code == 404


def test_list_pagination_and_ordering(client, db, staff):
    supplier = make_supplier(db)
    for offset in range(5):
        make_issue(db, supplier, staff["manager"], reported_date=date.today() - timedelta(days=offset))
    headers = auth(staff["engineer"])

    page1 = client.get("/api/quality-issues?page=1&limit=2", headers=headers).json()
    page3 = client.get("/api/quality-issues?page=3&limit=2", headers=headers).json()
    assert (page1["total"], page1["pages"], page1["page"], page1["limit"]) == (5, 3, 1, 2)
    assert len(page1["items"]) == 2 and len(page3["items"]) == 1
    dates = [i["reportedDate"] for i in page1["items"]]
    assert dates == sorted(dates, reverse=True) and dates[0] == date.today().isoformat()
    assert client.get("/api/quality-issues?page=9&limit=2", headers=headers).json()["items"] == []
    for bad in ("page=0", "limit=0", "limit=101", "page=abc"):
        assert client.get(f"/api/quality-issues?{bad}", headers=headers).status_code == 422


def test_list_filters(client, db, staff):
    s1, s2 = make_supplier(db, name="First Co"), make_supplier(db, name="Second Co")
    a = make_issue(db, s1, staff["manager"], assignee=staff["engineer"], severity="CRITICAL", status="OPEN", title="Cracked housing", part_number="HX-1")
    b = make_issue(db, s1, staff["manager"], severity="LOW", status="CLOSED", title="Scratch on cover")
    c = make_issue(db, s2, staff["manager"], assignee=staff["other_engineer"], severity="CRITICAL", status="UNDER_REVIEW", title="Wrong material")
    headers = auth(staff["manager"])
    ids = lambda q: sorted(i["id"] for i in client.get(f"/api/quality-issues?{q}", headers=headers).json()["items"])  # noqa: E731

    assert ids("status=OPEN") == [a.id]
    assert ids("severity=CRITICAL") == sorted([a.id, c.id])
    assert ids(f"supplier_id={s1.id}") == sorted([a.id, b.id])
    assert ids(f"assigned_engineer_id={staff['other_engineer'].id}") == [c.id]
    assert ids("severity=CRITICAL&status=UNDER_REVIEW") == [c.id]
    assert ids("search=cracked") == [a.id]
    assert ids("search=hx-1") == [a.id]
    assert ids("search=second") == [c.id]  # matches supplier name
    assert ids(f"search={a.issue_number.lower()}") == [a.id]
    assert ids("search=%25") == [] and ids("search=_") == []  # LIKE wildcards are escaped
    assert ids("search=zzz-nothing") == []
    assert client.get("/api/quality-issues?status=BOGUS", headers=headers).status_code == 422
    assert client.get("/api/quality-issues?severity=BOGUS", headers=headers).status_code == 422
    assert client.get("/api/quality-issues", headers=headers).json()["total"] == 3


def test_supplier_user_only_sees_their_suppliers_issues(client, db, staff):
    own, other = make_supplier(db), make_supplier(db)
    mine = make_issue(db, own, staff["manager"])
    theirs = make_issue(db, other, staff["manager"])
    user = make_user(db, Role.SUPPLIER_USER, supplier=own)
    headers = auth(user)

    listing = client.get("/api/quality-issues", headers=headers).json()
    assert [i["id"] for i in listing["items"]] == [mine.id] and listing["total"] == 1
    # Asking for another supplier explicitly still yields nothing.
    assert client.get(f"/api/quality-issues?supplier_id={other.id}", headers=headers).json()["items"] == []
    assert client.get(f"/api/quality-issues/{mine.id}", headers=headers).status_code == 200
    assert client.get(f"/api/quality-issues/{theirs.id}", headers=headers).status_code == 404

    detail = client.get(f"/api/quality-issues/{mine.id}", headers=headers).json()
    assert detail["permissions"] == {"canEdit": False, "canChangeStatus": False, "canAssign": False}


def test_supplier_user_cannot_modify_issues_even_their_own(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"])
    headers = auth(make_user(db, Role.SUPPLIER_USER, supplier=supplier))
    url = f"/api/quality-issues/{issue.id}"
    assert client.put(url, json={"title": "hacked"}, headers=headers).status_code == 403
    assert client.patch(f"{url}/status", json={"status": "CLOSED"}, headers=headers).status_code == 403
    assert client.patch(f"{url}/assign", json={"assignedEngineerId": None}, headers=headers).status_code == 403


def test_supplier_user_modifying_other_suppliers_issue_gets_not_found(client, db, staff):
    own, other = make_supplier(db), make_supplier(db)
    issue = make_issue(db, other, staff["manager"])
    headers = auth(make_user(db, Role.SUPPLIER_USER, supplier=own))
    # Hidden records are "not found" for every operation, so their existence is not revealed.
    assert client.get(f"/api/quality-issues/{issue.id}", headers=headers).status_code == 404
    assert client.put(f"/api/quality-issues/{issue.id}", json={"title": "x"}, headers=headers).status_code == 404
    assert client.patch(f"/api/quality-issues/{issue.id}/status", json={"status": "UNDER_REVIEW"}, headers=headers).status_code == 404


def test_unlinked_supplier_user_sees_nothing(client, db, staff):
    supplier = make_supplier(db)
    make_issue(db, supplier, staff["manager"])
    headers = auth(make_user(db, Role.SUPPLIER_USER))  # no supplier
    assert client.get("/api/quality-issues", headers=headers).json()["items"] == []
    assert client.get("/api/suppliers", headers=headers).json() == []


# --- update ----------------------------------------------------------------------


def test_assigned_engineer_updates_issue_and_audit_fields_are_set(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"], assignee=staff["engineer"])
    response = client.put(
        f"/api/quality-issues/{issue.id}",
        json={"title": "Updated title", "severity": "CRITICAL", "material": "EN8", "quantityInspected": 20, "quantityAffected": 4},
        headers=auth(staff["engineer"]),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Updated title" and body["severity"] == "CRITICAL" and body["material"] == "EN8"
    assert body["updatedById"] == staff["engineer"].id and body["updatedByName"] == "Eng One"
    assert body["createdById"] == staff["manager"].id  # creator never changes
    assert body["partNumber"] == issue.part_number  # untouched fields preserved
    assert body["updatedAt"] >= body["createdAt"]


def test_manager_edits_any_issue_but_not_the_supplier(client, db, staff):
    supplier, other = make_supplier(db), make_supplier(db)
    issue = make_issue(db, supplier, staff["engineer"], assignee=staff["engineer"])
    headers = auth(staff["manager"])
    assert client.put(f"/api/quality-issues/{issue.id}", json={"description": "Reviewed"}, headers=headers).status_code == 200
    moved = client.put(f"/api/quality-issues/{issue.id}", json={"supplierId": other.id}, headers=headers)
    assert moved.status_code == 200 and moved.json()["supplierId"] == supplier.id  # supplier is immutable


def test_update_validation(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"], assignee=staff["engineer"], quantity_inspected=10, reported_date=date.today())
    headers = auth(staff["manager"])
    put = lambda body: client.put(f"/api/quality-issues/{issue.id}", json=body, headers=headers)  # noqa: E731
    assert put({"severity": "EXTREME"}).status_code == 422
    assert put({"title": None}).status_code == 422
    assert put({"title": ""}).status_code == 422
    assert put({"quantityAffected": 99}).status_code == 400  # compared with the stored quantityInspected
    assert put({"dueDate": (date.today() - timedelta(days=3)).isoformat()}).status_code == 400
    assert put({"dueDate": None}).status_code == 200  # optional fields can be cleared
    assert client.put("/api/quality-issues/99999", json={"title": "x"}, headers=headers).status_code == 404


# --- status workflow -------------------------------------------------------------


def test_full_happy_path_through_the_workflow(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"], assignee=staff["engineer"])
    headers = auth(staff["engineer"])
    for target in ("UNDER_REVIEW", "CONTAINMENT", "CORRECTIVE_ACTION", "VERIFICATION", "CLOSED"):
        response = client.patch(f"/api/quality-issues/{issue.id}/status", json={"status": target}, headers=headers)
        assert response.status_code == 200 and response.json()["status"] == target, target
    assert response.json()["updatedById"] == staff["engineer"].id
    assert response.json()["allowedStatuses"] == ["OPEN"]  # can only be re-opened


@pytest.mark.parametrize(
    "current,target",
    [
        ("OPEN", "CLOSED"),
        ("OPEN", "VERIFICATION"),
        ("OPEN", "OPEN"),
        ("UNDER_REVIEW", "CLOSED"),
        ("CONTAINMENT", "CLOSED"),
        ("CORRECTIVE_ACTION", "CLOSED"),
        ("CLOSED", "VERIFICATION"),
        ("REJECTED", "CLOSED"),
    ],
)
def test_invalid_transitions_are_conflicts(client, db, staff, current, target):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"], assignee=staff["engineer"], status=current)
    response = client.patch(f"/api/quality-issues/{issue.id}/status", json={"status": target}, headers=auth(staff["manager"]))
    assert response.status_code == 409
    assert "Allowed:" in response.json()["detail"]
    db.refresh(issue)
    assert issue.status == current  # nothing changed


def test_verification_can_fail_back_and_closed_issue_can_reopen(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"], assignee=staff["engineer"], status="VERIFICATION")
    headers = auth(staff["manager"])
    url = f"/api/quality-issues/{issue.id}/status"
    assert client.patch(url, json={"status": "CORRECTIVE_ACTION"}, headers=headers).status_code == 200
    issue.status = "CLOSED"
    db.commit()
    assert client.patch(url, json={"status": "OPEN"}, headers=headers).status_code == 200


def test_status_validation(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"])
    headers = auth(staff["manager"])
    url = f"/api/quality-issues/{issue.id}/status"
    assert client.patch(url, json={"status": "FIXED"}, headers=headers).status_code == 422
    assert client.patch(url, json={}, headers=headers).status_code == 422
    assert client.patch("/api/quality-issues/99999/status", json={"status": "UNDER_REVIEW"}, headers=headers).status_code == 404


# --- assignment ------------------------------------------------------------------


def test_manager_assigns_reassigns_and_unassigns(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"])
    headers = auth(staff["manager"])
    url = f"/api/quality-issues/{issue.id}/assign"

    first = client.patch(url, json={"assignedEngineerId": staff["engineer"].id}, headers=headers).json()
    assert first["assignedEngineerName"] == "Eng One" and first["updatedById"] == staff["manager"].id
    again = client.patch(url, json={"assignedEngineerId": staff["other_engineer"].id}, headers=headers).json()
    assert again["assignedEngineerName"] == "Eng Two"
    cleared = client.patch(url, json={"assignedEngineerId": None}, headers=headers).json()
    assert cleared["assignedEngineerId"] is None


def test_assign_rejects_invalid_assignees_and_engineers(client, db, staff):
    supplier = make_supplier(db)
    issue = make_issue(db, supplier, staff["manager"], assignee=staff["engineer"])
    url = f"/api/quality-issues/{issue.id}/assign"
    headers = auth(staff["manager"])
    assert client.patch(url, json={"assignedEngineerId": 99999}, headers=headers).status_code == 400
    assert client.patch(url, json={"assignedEngineerId": staff["admin"].id}, headers=headers).status_code == 400
    # An engineer cannot hand the issue to themselves or anyone else.
    assert client.patch(url, json={"assignedEngineerId": staff["other_engineer"].id}, headers=auth(staff["engineer"])).status_code == 403


def test_assignees_endpoint_lists_only_active_engineers(client, db, staff):
    make_user(db, Role.QUALITY_ENGINEER, is_active=False)
    make_user(db, Role.SUPPLIER_USER)
    people = client.get("/api/quality-issues/assignees", headers=auth(staff["manager"])).json()
    assert sorted(p["fullName"] for p in people) == ["Eng One", "Eng Two"]
    assert set(people[0]) == {"id", "fullName", "role"}  # no e-mails or other personal data


def test_sql_injection_in_search_is_harmless(client, db, staff):
    supplier = make_supplier(db)
    make_issue(db, supplier, staff["manager"])
    response = client.get("/api/quality-issues?search=' OR 1=1; DROP TABLE users;--", headers=auth(staff["manager"]))
    assert response.status_code == 200 and response.json()["total"] == 0
    assert client.get("/api/users", headers=auth(staff["admin"])).status_code == 200


def test_controlled_vocabularies_match_the_specification(client):
    schema = client.get("/openapi.json").json()["components"]["schemas"]
    assert list(IssueSeverity) == ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert set(schema["IssueStatus"]["enum"]) == {s.value for s in IssueStatus}
