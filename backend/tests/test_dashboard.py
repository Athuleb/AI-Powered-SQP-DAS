from app.models.enums import Role
from tests.factories import auth, make_issue, make_supplier, make_user


def make_world(db):
    manager = make_user(db, Role.QUALITY_MANAGER)
    active_a = make_supplier(db, status="ACTIVE")
    active_b = make_supplier(db, status="ACTIVE")
    make_supplier(db, status="INACTIVE")
    make_supplier(db, status="SUSPENDED")

    def issue(supplier, status, severity="MEDIUM"):
        return make_issue(db, supplier, manager, status=status, severity=severity)

    issue(active_a, "OPEN")
    issue(active_a, "OPEN", "CRITICAL")
    issue(active_a, "UNDER_REVIEW")
    issue(active_b, "UNDER_REVIEW", "CRITICAL")
    issue(active_b, "CONTAINMENT")
    issue(active_b, "CORRECTIVE_ACTION", "CRITICAL")
    issue(active_b, "VERIFICATION")
    issue(active_b, "CLOSED", "CRITICAL")  # resolved: not counted as critical
    issue(active_b, "CLOSED")
    issue(active_b, "REJECTED", "CRITICAL")  # resolved: not counted as critical
    return manager, active_a, active_b


def test_dashboard_requires_authentication(client):
    assert client.get("/api/dashboard").status_code == 401


def test_dashboard_counts_come_from_the_database(client, db):
    manager, *_ = make_world(db)
    body = client.get("/api/dashboard", headers=auth(manager)).json()
    assert body["stats"] == {
        "totalSuppliers": 4,
        "activeSuppliers": 2,
        "openIssues": 2,
        "underReview": 2,
        "criticalIssues": 3,  # OPEN, UNDER_REVIEW and CORRECTIVE_ACTION criticals
        "closedIssues": 2,
        "pendingActions": 3,  # CONTAINMENT + CORRECTIVE_ACTION + VERIFICATION
    }
    assert len(body["recentIssues"]) == 3


def test_dashboard_changes_when_data_changes(client, db):
    manager, active_a, _ = make_world(db)
    headers = auth(manager)
    before = client.get("/api/dashboard", headers=headers).json()["stats"]
    make_issue(db, active_a, manager, status="OPEN")
    make_supplier(db, status="ACTIVE")
    after = client.get("/api/dashboard", headers=headers).json()["stats"]
    assert after["openIssues"] == before["openIssues"] + 1
    assert after["totalSuppliers"] == before["totalSuppliers"] + 1
    assert after["activeSuppliers"] == before["activeSuppliers"] + 1


def test_dashboard_on_empty_database_is_all_zeroes(client, db):
    user = make_user(db, Role.QUALITY_ENGINEER)
    body = client.get("/api/dashboard", headers=auth(user)).json()
    assert set(body["stats"].values()) == {0} and body["recentIssues"] == []


def test_supplier_user_dashboard_is_scoped_to_their_supplier(client, db):
    manager, active_a, active_b = make_world(db)
    user = make_user(db, Role.SUPPLIER_USER, supplier=active_a)
    body = client.get("/api/dashboard", headers=auth(user)).json()
    assert body["stats"] == {
        "totalSuppliers": 1,
        "activeSuppliers": 1,
        "openIssues": 2,
        "underReview": 1,
        "criticalIssues": 1,
        "closedIssues": 0,
        "pendingActions": 0,
    }
    assert {i["supplierId"] for i in body["recentIssues"]} == {active_a.id}


def test_recent_issues_are_newest_first(client, db):
    manager, *_ = make_world(db)
    items = client.get("/api/dashboard", headers=auth(manager)).json()["recentIssues"]
    dates = [i["reportedDate"] for i in items]
    assert dates == sorted(dates, reverse=True)
