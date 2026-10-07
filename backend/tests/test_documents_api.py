"""List / detail / download / extraction / update / archive / delete / reprocess, associations and counts."""

import pytest

from app.models.document import Document
from app.models.enums import Role
from app.services.documents.processors import set_ocr_processor
from app.services.storage import get_storage
from app.tools import sample_documents as samples
from tests.doc_helpers import get, install_fake_ocr, upload_ok
from tests.factories import auth, make_issue, make_supplier, make_user


@pytest.fixture(autouse=True)
def fake_ocr():
    install_fake_ocr()
    yield
    set_ocr_processor(None)


@pytest.fixture
def admin(db):
    return make_user(db, Role.ADMIN)


@pytest.fixture
def manager(db):
    return make_user(db, Role.QUALITY_MANAGER)


@pytest.fixture
def world(db, admin):
    """Two suppliers, one issue on the first."""
    supplier = make_supplier(db, name="ABC Components")
    other = make_supplier(db, name="Zeta Forgings")
    issue = make_issue(db, supplier, admin)
    return supplier, other, issue


# --- associations --------------------------------------------------------------------------


def test_supplier_association(client, admin, world):
    supplier, _, _ = world
    created = upload_ok(client, admin, "a.csv", samples.make_csv(), supplier_id=supplier.id)
    assert created["supplierId"] == supplier.id and created["supplierName"] == "ABC Components"
    assert created["qualityIssueId"] is None


def test_issue_association_also_sets_the_supplier(client, admin, world):
    supplier, _, issue = world
    created = upload_ok(client, admin, "a.csv", samples.make_csv(), quality_issue_id=issue.id)
    assert created["qualityIssueId"] == issue.id and created["issueNumber"] == issue.issue_number
    assert created["supplierId"] == supplier.id  # derived from the issue


def test_document_without_supplier_or_issue_is_allowed(client, admin):
    created = upload_ok(client, admin, "a.csv", samples.make_csv())
    assert created["supplierId"] is None and created["qualityIssueId"] is None


def test_invalid_supplier_and_issue_are_rejected(client, db, admin, world):
    from tests.doc_helpers import upload

    assert upload(client, admin, "a.csv", samples.make_csv(), supplier_id=99999).status_code == 404
    assert upload(client, admin, "a.csv", samples.make_csv(), quality_issue_id=99999).status_code == 404
    assert db.query(Document).count() == 0


def test_issue_and_supplier_must_agree(client, admin, world):
    from tests.doc_helpers import upload

    _, other, issue = world
    response = upload(client, admin, "a.csv", samples.make_csv(), quality_issue_id=issue.id, supplier_id=other.id)
    assert response.status_code == 400 and "different supplier" in response.json()["detail"]


def test_patch_reassociates_and_edits_metadata(client, admin, world):
    supplier, other, issue = world
    doc = upload_ok(client, admin, "a.csv", samples.make_csv(), quality_issue_id=issue.id)
    response = client.patch(
        f"/api/documents/{doc['id']}", headers=auth(admin),
        json={"description": "Sorted lot", "documentCategory": "NCR"},
    )
    assert response.status_code == 200
    assert response.json()["description"] == "Sorted lot" and response.json()["documentCategory"] == "NCR"
    # moving to another supplier detaches the old issue
    moved = client.patch(f"/api/documents/{doc['id']}", headers=auth(admin), json={"supplierId": other.id}).json()
    assert moved["supplierId"] == other.id and moved["qualityIssueId"] is None
    # an explicit null removes the association; the category cannot be nulled
    cleared = client.patch(f"/api/documents/{doc['id']}", headers=auth(admin), json={"supplierId": None}).json()
    assert cleared["supplierId"] is None
    assert client.patch(f"/api/documents/{doc['id']}", headers=auth(admin), json={"documentCategory": None}).status_code == 422
    assert client.patch(f"/api/documents/{doc['id']}", headers=auth(admin), json={"supplierId": 99999}).status_code == 404


# --- list, filters, search ---------------------------------------------------------------------


def test_list_filters_search_and_pagination(client, admin, world):
    supplier, other, issue = world
    upload_ok(client, admin, "inspection_a.pdf", samples.make_text_pdf(), supplier_id=supplier.id,
              document_category="INSPECTION_REPORT", description="First article")
    upload_ok(client, admin, "results.xlsx", samples.make_xlsx(), quality_issue_id=issue.id, document_category="TEST_REPORT")
    upload_ok(client, admin, "photo.png", samples.make_png(), supplier_id=other.id, document_category="PHOTOS")
    upload_ok(client, admin, "extra.csv", samples.make_csv())

    def ids(**params):
        response = client.get("/api/documents", params=params, headers=auth(admin))
        assert response.status_code == 200, response.text
        return [d["fileName"] for d in response.json()["items"]]

    assert ids() == ["extra.csv", "photo.png", "results.xlsx", "inspection_a.pdf"]  # newest first
    assert ids(supplier_id=supplier.id) == ["results.xlsx", "inspection_a.pdf"]
    assert ids(quality_issue_id=issue.id) == ["results.xlsx"]
    assert ids(category="PHOTOS") == ["photo.png"]
    assert ids(file_type="PDF") == ["inspection_a.pdf"]
    assert ids(file_type="EXCEL") == ["results.xlsx"]
    assert ids(processing_status="COMPLETED") and ids(processing_status="FAILED") == []
    assert ids(search="inspection") == ["inspection_a.pdf"]
    assert ids(search="first article") == ["inspection_a.pdf"]  # description
    assert ids(search="DOC-000003") == ["photo.png"]  # document number
    assert ids(search="zeta") == ["photo.png"]  # supplier name
    assert ids(search=issue.issue_number) == ["results.xlsx"]
    assert ids(search="100%_") == []  # LIKE wildcards are escaped

    page = client.get("/api/documents", params={"limit": 3, "page": 2}, headers=auth(admin)).json()
    assert page["total"] == 4 and page["pages"] == 2 and len(page["items"]) == 1 and page["page"] == 2
    assert client.get("/api/documents", params={"category": "BOGUS"}, headers=auth(admin)).status_code == 422
    assert client.get("/api/documents", params={"limit": 1000}, headers=auth(admin)).status_code == 422


def test_list_items_carry_the_card_summary(client, admin, world):
    supplier, _, issue = world
    upload_ok(client, admin, "results.xlsx", samples.make_xlsx(), quality_issue_id=issue.id)
    item = client.get("/api/documents", headers=auth(admin)).json()["items"][0]
    assert item["documentNumber"] == "DOC-000001" and item["processingStatus"] == "COMPLETED"
    assert item["sheetCount"] == 2 and item["ocrUsed"] is False and item["characterCount"] > 0
    assert item["supplierName"] == supplier.name and item["issueNumber"] == issue.issue_number
    for hidden in ("storageKey", "storage_key", "checksumSha256"):
        assert hidden not in item


def test_list_does_not_load_extracted_text(client, admin, db):
    """The list endpoint must not drag every document's text out of the database."""
    from sqlalchemy import event

    from app.database.connection import engine

    upload_ok(client, admin, "a.pdf", samples.make_text_pdf())
    statements = []

    def record(conn, cursor, statement, *rest):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        client.get("/api/documents", headers=auth(admin))
    finally:
        event.remove(engine, "before_cursor_execute", record)
    selects = [s for s in statements if "FROM documents" in s]
    assert selects and not any("extracted_text" in s for s in selects)
    assert len(selects) <= 3  # count + page (no per-row queries)


# --- detail ---------------------------------------------------------------------------------


def test_detail_shows_processing_status_and_permissions(client, admin):
    created = upload_ok(client, admin, "r.pdf", samples.make_text_pdf())
    detail = get(client, admin, f"/{created['id']}").json()
    assert detail["processingStatus"] == "COMPLETED" and detail["pageCount"] == 2 and detail["ocrUsed"] is False
    assert detail["permissions"] == {"canEdit": True, "canArchive": True, "canDelete": True, "canReprocess": True}
    assert detail["uploadedAt"] and detail["processedAt"] and detail["checksumSha256"]
    assert get(client, admin, "/99999").status_code == 404


def test_scanned_pdf_reports_ocr_in_the_summary(client, admin):
    created = upload_ok(client, admin, "scan.pdf", samples.make_scanned_pdf())
    detail = get(client, admin, f"/{created['id']}").json()
    assert detail["ocrUsed"] is True and detail["pageCount"] == 1


# --- download -------------------------------------------------------------------------------


def test_download_streams_the_original_bytes(client, db, admin):
    data = samples.make_text_pdf()
    created = upload_ok(client, admin, "Inspection Report.pdf", data)
    response = get(client, admin, f"/{created['id']}/download")
    assert response.status_code == 200 and response.content == data
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("attachment;")
    assert "Inspection Report.pdf" in response.headers["content-disposition"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["content-length"] == str(len(data))
    storage_key = db.get(Document, created["id"]).storage_key
    assert storage_key not in str(response.headers) and "storage" not in response.headers["content-disposition"].lower()


def test_inline_is_only_allowed_for_pdfs_and_images(client, admin):
    pdf = upload_ok(client, admin, "r.pdf", samples.make_text_pdf())
    assert get(client, admin, f"/{pdf['id']}/download?disposition=inline").headers["content-disposition"].startswith("inline;")
    xlsx = upload_ok(client, admin, "r.xlsx", samples.make_xlsx())
    response = get(client, admin, f"/{xlsx['id']}/download?disposition=inline")
    assert response.headers["content-disposition"].startswith("attachment;")
    assert get(client, admin, f"/{pdf['id']}/download?disposition=evil").status_code == 422


def test_download_when_the_file_is_gone_is_a_clean_404(client, db, admin):
    created = upload_ok(client, admin, "r.csv", samples.make_csv())
    get_storage().delete(db.get(Document, created["id"]).storage_key)
    response = get(client, admin, f"/{created['id']}/download")
    assert response.status_code == 404 and "no longer available" in response.json()["detail"]


def test_download_requires_authentication(client, admin):
    created = upload_ok(client, admin, "r.csv", samples.make_csv())
    assert client.get(f"/api/documents/{created['id']}/download").status_code == 401


# --- archive / delete / reprocess -------------------------------------------------------------


def test_archive_hides_from_default_list_and_restore_brings_it_back(client, manager):
    created = upload_ok(client, manager, "r.csv", samples.make_csv())
    path = f"/api/documents/{created['id']}/status"
    archived = client.patch(path, json={"status": "ARCHIVED"}, headers=auth(manager))
    assert archived.status_code == 200 and archived.json()["status"] == "ARCHIVED" and archived.json()["archivedAt"]
    assert client.get("/api/documents", headers=auth(manager)).json()["total"] == 0
    shown = client.get("/api/documents", params={"status": "ARCHIVED"}, headers=auth(manager)).json()
    assert shown["total"] == 1
    assert get(client, manager, f"/{created['id']}").status_code == 200  # still readable
    assert client.post(f"/api/documents/{created['id']}/process", headers=auth(manager)).status_code == 409
    restored = client.patch(path, json={"status": "ACTIVE"}, headers=auth(manager)).json()
    assert restored["status"] == "ACTIVE" and restored["archivedAt"] is None
    assert client.get("/api/documents", headers=auth(manager)).json()["total"] == 1
    assert client.patch(path, json={"status": "DELETED"}, headers=auth(manager)).status_code == 400


def test_delete_is_a_soft_delete_by_admin_only(client, db, admin, manager):
    created = upload_ok(client, manager, "r.csv", samples.make_csv())
    assert client.delete(f"/api/documents/{created['id']}", headers=auth(manager)).status_code == 403
    assert client.delete(f"/api/documents/{created['id']}", headers=auth(admin)).status_code == 204
    assert get(client, admin, f"/{created['id']}").status_code == 404
    assert get(client, admin, f"/{created['id']}/download").status_code == 404
    assert get(client, admin, f"/{created['id']}/extraction").status_code == 404
    assert client.get("/api/documents", params={"status": "DELETED"}, headers=auth(admin)).json()["total"] == 0
    # the evidence itself is retained
    row = db.get(Document, created["id"])
    assert row.status == "DELETED" and row.deleted_at is not None and get_storage().exists(row.storage_key)


def test_reprocess_requires_a_finished_document(client, db, admin):
    created = upload_ok(client, admin, "r.csv", samples.make_csv())
    again = client.post(f"/api/documents/{created['id']}/process", headers=auth(admin))
    assert again.status_code == 202
    assert get(client, admin, f"/{created['id']}").json()["processingStatus"] == "COMPLETED"
    assert client.post("/api/documents/99999/process", headers=auth(admin)).status_code == 404


# --- extraction access ------------------------------------------------------------------------


def test_extraction_while_pending_is_a_conflict(client, db, admin):
    created = upload_ok(client, admin, "r.csv", samples.make_csv())
    row = db.get(Document, created["id"])
    row.processing_status = "PROCESSING"
    db.commit()
    response = get(client, admin, f"/{created['id']}/extraction")
    assert response.status_code == 409 and "still being processed" in response.json()["detail"]


# --- counts ---------------------------------------------------------------------------------


def test_supplier_and_issue_details_show_document_counts(client, db, admin, world):
    supplier, other, issue = world
    upload_ok(client, admin, "a.csv", samples.make_csv(), quality_issue_id=issue.id)
    upload_ok(client, admin, "b.pdf", samples.make_text_pdf(), supplier_id=supplier.id)
    failed = upload_ok(client, admin, "bad.pdf", samples.make_corrupt_pdf(), supplier_id=supplier.id)
    pending = upload_ok(client, admin, "c.csv", samples.make_csv(), supplier_id=supplier.id)
    gone = upload_ok(client, admin, "d.csv", samples.make_csv(), supplier_id=supplier.id)
    db.query(Document).filter(Document.id == pending["id"]).update({"processing_status": "PROCESSING"})
    db.commit()
    client.patch(f"/api/documents/{gone['id']}/status", json={"status": "ARCHIVED"}, headers=auth(admin))

    counts = client.get(f"/api/suppliers/{supplier.id}", headers=auth(admin)).json()["documentCounts"]
    assert counts == {"total": 4, "processed": 2, "processing": 1, "failed": 1}  # archived one not counted
    assert failed["id"]
    issue_counts = client.get(f"/api/quality-issues/{issue.id}", headers=auth(admin)).json()["documentCounts"]
    assert issue_counts == {"total": 1, "processed": 1, "processing": 0, "failed": 0}
    empty = client.get(f"/api/suppliers/{other.id}", headers=auth(admin)).json()["documentCounts"]
    assert empty == {"total": 0, "processed": 0, "processing": 0, "failed": 0}


def test_swagger_documents_the_endpoints(client):
    spec = client.get("/openapi.json").json()
    paths = spec["paths"]
    for path, methods in {
        "/api/documents": {"get"},
        "/api/documents/upload": {"post"},
        "/api/documents/options": {"get"},
        "/api/documents/{document_id}": {"get", "patch", "delete"},
        "/api/documents/{document_id}/status": {"patch"},
        "/api/documents/{document_id}/download": {"get"},
        "/api/documents/{document_id}/extraction": {"get"},
        "/api/documents/{document_id}/process": {"post"},
    }.items():
        assert methods <= set(paths[path]), path
    upload_schema = spec["components"]["schemas"]["Body_upload_document_api_documents_upload_post"]
    assert {"file", "supplier_id", "quality_issue_id", "document_category", "description"} <= set(upload_schema["properties"])
    assert "multipart/form-data" in paths["/api/documents/upload"]["post"]["requestBody"]["content"]
