"""Who may upload, see, download, edit, archive, delete and reprocess documents."""

import pytest

from app.models.enums import Role
from app.services.documents.processors import set_ocr_processor
from app.tools import sample_documents as samples
from tests.doc_helpers import get, install_fake_ocr, upload, upload_ok
from tests.factories import auth, make_issue, make_supplier, make_user


@pytest.fixture(autouse=True)
def fake_ocr():
    install_fake_ocr()
    yield
    set_ocr_processor(None)


@pytest.fixture
def cast(db):
    """Everyone involved: two suppliers, an internal team, and supplier users for each supplier."""
    abc = make_supplier(db, name="ABC Components")
    zeta = make_supplier(db, name="Zeta Forgings")
    admin = make_user(db, Role.ADMIN)
    manager = make_user(db, Role.QUALITY_MANAGER)
    engineer = make_user(db, Role.QUALITY_ENGINEER)
    other_engineer = make_user(db, Role.QUALITY_ENGINEER)
    abc_user = make_user(db, Role.SUPPLIER_USER, supplier=abc)
    zeta_user = make_user(db, Role.SUPPLIER_USER, supplier=zeta)
    unlinked = make_user(db, Role.SUPPLIER_USER)
    assigned_issue = make_issue(db, abc, admin, assignee=engineer)
    unassigned_issue = make_issue(db, abc, admin, assignee=other_engineer)
    zeta_issue = make_issue(db, zeta, admin)
    return dict(zeta_issue=zeta_issue, abc=abc, zeta=zeta, admin=admin, manager=manager, engineer=engineer, other_engineer=other_engineer,
                abc_user=abc_user, zeta_user=zeta_user, unlinked=unlinked,
                assigned_issue=assigned_issue, unassigned_issue=unassigned_issue)


CSV = samples.make_csv()


# --- upload ---------------------------------------------------------------------------------


@pytest.mark.parametrize("role", ["admin", "manager", "engineer"])
def test_internal_roles_can_upload_general_and_supplier_documents(client, cast, role):
    assert upload(client, cast[role], "a.csv", CSV).status_code == 201
    assert upload(client, cast[role], "a.csv", CSV, supplier_id=cast["zeta"].id).status_code == 201


def test_admin_and_manager_can_upload_to_any_issue(client, cast):
    for role in ("admin", "manager"):
        assert upload(client, cast[role], "a.csv", CSV, quality_issue_id=cast["unassigned_issue"].id).status_code == 201


def test_engineer_uploads_only_to_issues_they_may_edit(client, cast):
    ok = upload(client, cast["engineer"], "a.csv", CSV, quality_issue_id=cast["assigned_issue"].id)
    assert ok.status_code == 201
    denied = upload(client, cast["engineer"], "a.csv", CSV, quality_issue_id=cast["unassigned_issue"].id)
    assert denied.status_code == 403


def test_supplier_user_uploads_only_for_their_own_supplier(client, cast):
    own = upload_ok(client, cast["abc_user"], "a.csv", CSV)  # no ids: attached to their supplier
    assert own["supplierId"] == cast["abc"].id
    assert upload(client, cast["abc_user"], "a.csv", CSV, supplier_id=cast["abc"].id).status_code == 201
    assert upload(client, cast["abc_user"], "a.csv", CSV, quality_issue_id=cast["assigned_issue"].id).status_code == 201
    # someone else's supplier looks like it does not exist
    assert upload(client, cast["abc_user"], "a.csv", CSV, supplier_id=cast["zeta"].id).status_code == 404
    other_issue = cast["zeta_issue"]
    assert upload(client, cast["abc_user"], "a.csv", CSV, quality_issue_id=other_issue.id).status_code == 404
    assert upload(client, cast["unlinked"], "a.csv", CSV).status_code == 403  # not linked to any supplier


def test_uploads_require_authentication(client):
    from io import BytesIO

    assert client.post("/api/documents/upload", files={"file": ("a.csv", BytesIO(CSV))}).status_code == 401
    assert client.get("/api/documents").status_code == 401


# --- visibility ---------------------------------------------------------------------------------


def test_supplier_users_only_see_their_own_suppliers_documents(client, cast):
    mine = upload_ok(client, cast["abc_user"], "mine.csv", CSV)
    theirs = upload_ok(client, cast["zeta_user"], "theirs.csv", CSV)
    internal = upload_ok(client, cast["admin"], "unattached.csv", CSV)

    names = lambda user, **p: [d["fileName"] for d in client.get("/api/documents", params=p, headers=auth(user)).json()["items"]]  # noqa: E731
    assert names(cast["abc_user"]) == ["mine.csv"]
    assert names(cast["zeta_user"]) == ["theirs.csv"]
    assert names(cast["abc_user"], supplier_id=cast["zeta"].id) == []  # the filter cannot widen the scope
    assert names(cast["unlinked"]) == []
    assert sorted(names(cast["admin"])) == ["mine.csv", "theirs.csv", "unattached.csv"]
    assert sorted(names(cast["engineer"])) == ["mine.csv", "theirs.csv", "unattached.csv"]

    for blocked in (theirs, internal):
        for path in ("", "/download", "/extraction"):
            assert get(client, cast["abc_user"], f"/{blocked['id']}{path}").status_code == 404, path
    assert get(client, cast["abc_user"], f"/{mine['id']}/download").status_code == 200
    assert get(client, cast["abc_user"], f"/{mine['id']}/extraction").status_code == 200


def test_supplier_users_cannot_manage_documents(client, cast):
    mine = upload_ok(client, cast["abc_user"], "mine.csv", CSV)
    h = auth(cast["abc_user"])
    assert get(client, cast["abc_user"], f"/{mine['id']}").json()["permissions"] == {
        "canEdit": False, "canArchive": False, "canDelete": False, "canReprocess": False}
    assert client.patch(f"/api/documents/{mine['id']}", json={"description": "x"}, headers=h).status_code == 403
    assert client.patch(f"/api/documents/{mine['id']}/status", json={"status": "ARCHIVED"}, headers=h).status_code == 403
    assert client.post(f"/api/documents/{mine['id']}/process", headers=h).status_code == 403
    assert client.delete(f"/api/documents/{mine['id']}", headers=h).status_code == 403


# --- management ---------------------------------------------------------------------------------


def test_engineer_manages_own_uploads_and_documents_on_issues_they_may_edit(client, cast):
    own = upload_ok(client, cast["engineer"], "own.csv", CSV)
    on_assigned = upload_ok(client, cast["admin"], "x.csv", CSV, quality_issue_id=cast["assigned_issue"].id)
    on_unassigned = upload_ok(client, cast["admin"], "y.csv", CSV, quality_issue_id=cast["unassigned_issue"].id)
    by_others = upload_ok(client, cast["manager"], "z.csv", CSV)
    h = auth(cast["engineer"])

    for allowed in (own, on_assigned):
        assert client.patch(f"/api/documents/{allowed['id']}", json={"description": "ok"}, headers=h).status_code == 200
        assert client.patch(f"/api/documents/{allowed['id']}/status", json={"status": "ARCHIVED"}, headers=h).status_code == 200
        assert client.post(f"/api/documents/{allowed['id']}/process", headers=h).status_code == 409  # archived
    for denied in (on_unassigned, by_others):
        assert client.patch(f"/api/documents/{denied['id']}", json={"description": "no"}, headers=h).status_code == 403
        assert client.patch(f"/api/documents/{denied['id']}/status", json={"status": "ARCHIVED"}, headers=h).status_code == 403
        assert client.post(f"/api/documents/{denied['id']}/process", headers=h).status_code == 403
        assert get(client, cast["engineer"], f"/{denied['id']}").status_code == 200  # but can read them
    assert client.delete(f"/api/documents/{own['id']}", headers=h).status_code == 403  # only admins delete


def test_manager_manages_everything_but_cannot_delete(client, cast):
    doc = upload_ok(client, cast["abc_user"], "mine.csv", CSV)
    h = auth(cast["manager"])
    assert client.patch(f"/api/documents/{doc['id']}", json={"description": "ok"}, headers=h).status_code == 200
    assert client.post(f"/api/documents/{doc['id']}/process", headers=h).status_code == 202
    assert client.patch(f"/api/documents/{doc['id']}/status", json={"status": "ARCHIVED"}, headers=h).status_code == 200
    assert client.delete(f"/api/documents/{doc['id']}", headers=h).status_code == 403


def test_admin_can_do_everything(client, cast):
    doc = upload_ok(client, cast["abc_user"], "mine.csv", CSV)
    h = auth(cast["admin"])
    assert client.patch(f"/api/documents/{doc['id']}", json={"description": "ok"}, headers=h).status_code == 200
    assert client.post(f"/api/documents/{doc['id']}/process", headers=h).status_code == 202
    assert client.delete(f"/api/documents/{doc['id']}", headers=h).status_code == 204


def test_deactivated_users_lose_access(client, db, cast):
    doc = upload_ok(client, cast["admin"], "a.csv", CSV)
    cast["engineer"].is_active = False
    db.commit()
    assert get(client, cast["engineer"], f"/{doc['id']}").status_code == 401
