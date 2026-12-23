"""Build phases.pdf from the inspected SQP-DAS repository.

Run with a Python that has ReportLab installed. This script does not change
the application. It writes only /Users/binil/Athul/AI-Powered-SQP-DAS/phases.pdf.
"""

from html import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    KeepTogether,
    ListFlowable,
    ListItem,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

OUT = "/Users/binil/Athul/AI-Powered-SQP-DAS/phases.pdf"
PAGE_W, PAGE_H = A4
LEFT = 16 * mm
RIGHT = 16 * mm
TOP = 18 * mm
BOTTOM = 16 * mm
CONTENT_W = PAGE_W - LEFT - RIGHT

NAVY = colors.HexColor("#0B4F9F")
NAVY_DARK = colors.HexColor("#083B78")
CHARCOAL = colors.HexColor("#18222E")
SLATE = colors.HexColor("#556170")
RULE = colors.HexColor("#D5DCE6")
ROW = colors.HexColor("#F4F7FB")
CODE_BG = colors.HexColor("#F7F8FA")
WARN_BG = colors.HexColor("#FFF6E8")
INFO_BG = colors.HexColor("#E7EFF9")
OK_BG = colors.HexColor("#E5F2E8")

STATUS_BG = {
    "Completed": colors.HexColor("#D9E8DC"),
    "Partially completed": colors.HexColor("#FFF3D6"),
    "Not started": colors.HexColor("#ECEFF3"),
    "Blocked": colors.HexColor("#F6D6D6"),
    "Needs verification": colors.HexColor("#E7EFF9"),
}


def S(name, **kw):
    base = dict(fontName="Times-Roman", fontSize=10.5, leading=14, textColor=CHARCOAL, alignment=TA_JUSTIFY)
    base.update(kw)
    return ParagraphStyle(name, **base)


STYLES = {
    "title": S("title", fontName="Times-Bold", fontSize=20, leading=24, alignment=TA_CENTER, textColor=NAVY_DARK),
    "subtitle": S("subtitle", fontName="Times-Bold", fontSize=12, leading=16, alignment=TA_CENTER, textColor=CHARCOAL),
    "center": S("center", alignment=TA_CENTER, textColor=SLATE, fontSize=10, leading=13),
    "h1": S("h1", fontName="Times-Bold", fontSize=15, leading=19, alignment=TA_LEFT, textColor=NAVY_DARK, spaceBefore=0, spaceAfter=6),
    "h2": S("h2", fontName="Times-Bold", fontSize=12, leading=15, alignment=TA_LEFT, textColor=NAVY, spaceBefore=8, spaceAfter=3),
    "h3": S("h3", fontName="Times-Bold", fontSize=11, leading=14, alignment=TA_LEFT, textColor=CHARCOAL, spaceBefore=6, spaceAfter=2),
    "body": S("body", spaceAfter=6),
    "bullet": S("bullet", alignment=TA_LEFT, leftIndent=2, spaceAfter=1, fontSize=10, leading=13),
    "th": S("th", fontName="Times-Bold", fontSize=8, leading=10, alignment=TA_LEFT, textColor=colors.white),
    "td": S("td", fontName="Times-Roman", fontSize=8, leading=10, alignment=TA_LEFT),
    "tdc": S("tdc", fontName="Times-Bold", fontSize=8, leading=10, alignment=TA_LEFT),
    "code": S("code", fontName="Courier", fontSize=8, leading=10.5, alignment=TA_LEFT),
    "caption": S("caption", fontName="Times-Italic", fontSize=8.5, leading=11, alignment=TA_LEFT, textColor=SLATE, spaceBefore=1, spaceAfter=8),
    "note": S("note", fontName="Times-Roman", fontSize=9.5, leading=12.5, alignment=TA_LEFT),
    "toc1": S("toc1", fontName="Times-Bold", fontSize=11, leading=15, alignment=TA_LEFT),
    "toc2": S("toc2", fontName="Times-Roman", fontSize=10, leading=13, alignment=TA_LEFT, leftIndent=10),
}


def e(text):
    return escape(str(text), quote=False)


class PhaseDoc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        name = flowable.style.name
        text = flowable.getPlainText()
        if text == "Contents":
            return
        if name == "h1":
            key = f"h1-{self.page}-{text[:48]}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=0, closed=False)
            self.notify("TOCEntry", (0, text, self.page))
        elif name == "h2":
            key = f"h2-{self.page}-{text[:48]}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=1, closed=False)
            self.notify("TOCEntry", (1, text, self.page))


def draw_page(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setFillColor(NAVY)
        canvas.rect(0, PAGE_H - 10 * mm, PAGE_W, 10 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Times-Roman", 8)
        canvas.drawString(LEFT, PAGE_H - 6.5 * mm, "SQP-DAS  ·  Phase status report")
        canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 6.5 * mm, "23 October 2026")
        canvas.setFillColor(NAVY)
        canvas.rect(0, 0, PAGE_W, 9 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Times-Roman", 8)
        canvas.drawString(LEFT, 3.5 * mm, "Report 1.0  ·  Application 0.3.0  ·  Not a release certificate")
        canvas.drawRightString(PAGE_W - RIGHT, 3.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def draw_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY_DARK)
    canvas.rect(0, PAGE_H - 88 * mm, PAGE_W, 88 * mm, fill=1, stroke=0)
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H - 92 * mm, PAGE_W, 4 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Times-Bold", 11)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H - 18 * mm, "COLLEGE PROJECT STATUS REPORT")
    text = canvas.beginText()
    text.setTextOrigin(18 * mm, PAGE_H - 34 * mm)
    text.setFont("Times-Bold", 15)
    text.setFillColor(colors.white)
    for line in (
        "AI-POWERED SUPPLIER QUALITY",
        "RESPONSE AND DOCUMENT",
        "AUTOMATION SYSTEM",
    ):
        text.textLine(line)
    canvas.drawText(text)
    canvas.setFont("Times-Roman", 11)
    canvas.drawString(18 * mm, PAGE_H - 72 * mm, "Development phases, current status,")
    canvas.drawString(18 * mm, PAGE_H - 78 * mm, "and remaining work")
    canvas.restoreState()


def P(text, style="body"):
    return Paragraph(text, STYLES[style])


def bullets(items):
    flow = []
    for item in items:
        flow.append(ListItem(P(e(item), "bullet"), leftIndent=10, bulletColor=NAVY))
    return ListFlowable(
        flow,
        bulletType="bullet",
        start="•",
        leftIndent=12,
        bulletFontName="Times-Roman",
        bulletFontSize=10,
        spaceBefore=1,
        spaceAfter=6,
    )


def code(text):
    safe = e(text).replace("\n", "<br/>")
    inner = Table([[Paragraph(safe, STYLES["code"])]], colWidths=[CONTENT_W - 8])
    inner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("BOX", (0, 0), (-1, -1), 0.4, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return [Spacer(1, 2), inner, Spacer(1, 6)]


def note(text, kind="info"):
    bg = WARN_BG if kind == "warn" else OK_BG if kind == "ok" else INFO_BG
    label = "Warning. " if kind == "warn" else "Result. " if kind == "ok" else "Note. "
    cell = Paragraph(f"<b>{label}</b>{text}", STYLES["note"])
    box = Table([[cell]], colWidths=[CONTENT_W])
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("BOX", (0, 0), (-1, -1), 0.6, NAVY if kind != "warn" else colors.HexColor("#9A5B00")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return [box, Spacer(1, 8)]


def caption(text):
    return P(e(text), "caption")


def table(headers, rows, widths, status_col=None):
    head = [P(e(h), "th") for h in headers]
    data = [head]
    for row in rows:
        data.append([P(e(cell), "tdc" if i == status_col else "td") for i, cell in enumerate(row)])
    tbl = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.3, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for i, row in enumerate(rows, start=1):
        if status_col is not None and row[status_col] in STATUS_BG:
            style.append(("BACKGROUND", (status_col, i), (status_col, i), STATUS_BG[row[status_col]]))
        elif i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ROW))
    tbl.setStyle(TableStyle(style))
    return tbl


PHASES = [
    {
        "n": 1,
        "title": "Project setup and architecture",
        "status": "Completed",
        "summary": "The repository, mobile app, API, and local configuration exist and can start.",
        "implemented": [
            "Monorepo with mobile/, backend/, database/, and docs/.",
            "Expo application version 0.3.0 in mobile/package.json and mobile/app.json.",
            "FastAPI application in backend/app/main.py, with /api/health and Swagger at /docs.",
            "Environment examples at the repository root, backend/.env.example, and mobile/.env.example.",
            "PostgreSQL connection on startup. A saved terminal log shows PostgreSQL connected and GET /api/health returning 200. That log was not produced by a fresh start during this inspection.",
        ],
        "evidence": [
            "backend/app/main.py, backend/app/core/config.py, mobile/package.json, database/setup.sh.",
            "This machine, checked on 23 October 2026: Python 3.13.16, Node.js v26.8.1, npm 11.19.0, PostgreSQL 17.11.",
        ],
        "missing": [
            "No container definition and no hosted environment. Those belong to Phase 15.",
        ],
        "risks": [
            "docs/ROADMAP.md still says document processing is only planned. The backend code has moved past that statement.",
        ],
        "remaining": [
            "Keep the roadmap and README status lines aligned with the code.",
        ],
        "order": "Already in place. Later phases should extend this layout rather than replace it.",
        "accept": [
            "A new developer can create the database, install both applications, and open the health endpoint using the documented commands.",
        ],
    },
    {
        "n": 2,
        "title": "Database and data models",
        "status": "Completed",
        "summary": "The tables needed by the current application exist, with migrations and relationships.",
        "implemented": [
            "Alembic revisions 0001, 0002, and 0003.",
            "Tables: users, suppliers, quality_issues, documents, document_extractions.",
            "Roles, supplier status, issue severity, issue status, document category, document status, processing status, and file type are controlled string values in backend/app/models/enums.py.",
            "Issue and document numbers use database sequences.",
            "Migration 0003 makes created_by and uploaded_by nullable and uses ON DELETE SET NULL, so a development user reset does not delete issues or files.",
            "python -m app.seed inserts suppliers and quality issues. It does not create login accounts.",
        ],
        "evidence": [
            "backend/app/models/ and backend/alembic/versions/.",
            "API tests create and read these rows. The 23 October 2026 pytest run passed.",
        ],
        "missing": [
            "No tables for SCAR, 8D, FAIR, notifications, AI drafts, or approvals.",
        ],
        "risks": [
            "Downgrade of 0003 fails if any user foreign key is already null.",
        ],
        "remaining": [
            "Add new tables only when Phases 8 to 11 are implemented. Do not invent them in advance.",
        ],
        "order": "Required before authentication, suppliers, issues, and documents.",
        "accept": [
            "alembic upgrade head creates the five application tables, and the existing API tests can read and write them.",
        ],
    },
    {
        "n": 3,
        "title": "Authentication and user management",
        "status": "Partially completed",
        "summary": "Sign-in, registration, roles, and admin setup work. Password recovery does not.",
        "implemented": [
            "POST /api/auth/login returns a JWT access token. GET /api/auth/me reloads the user from PostgreSQL.",
            "Public registration for Quality Engineer and Supplier User. Supplier User must be linked to an active supplier.",
            "Admin registration is rejected. Quality Manager registration stays closed unless ALLOW_PUBLIC_MANAGER_REGISTRATION is true.",
            "Passwords are hashed with bcrypt. A password must be at least 8 characters and contain a letter and a number.",
            "The phone stores the token in expo-secure-store. Logout deletes that token on the device. There is no server-side session.",
            "Admins can list, create, update, and activate or deactivate users. An admin cannot deactivate or change their own role.",
            "python -m app.bootstrap_admin creates the first administrator only, and only when INITIAL_ADMIN_SECRET matches. It refuses to run in production and refuses when an administrator already exists.",
            "python -m app.reset_demo_users --confirm deletes only the seven former seed emails and keeps suppliers, issues, and documents. Normal seed does not recreate those logins.",
        ],
        "evidence": [
            "backend/app/api/routes/auth.py, backend/app/services/auth_service.py, backend/app/core/security.py, backend/app/core/permissions.py.",
            "backend/tests/test_auth.py (23), test_registration.py (14), test_users.py (11), test_authorization.py (39). All passed on 23 October 2026.",
            "mobile/src/screens/Login/LoginScreen.js, Register/RegisterScreen.js, and mobile/src/services/authService.js.",
        ],
        "missing": [
            "Forgot Password on the login screen calls showComingSoon. No reset email or reset API exists.",
            "Settings cannot change a password. There is no refresh token and no way to revoke a token before it expires.",
            "There is no login rate limit or lockout.",
        ],
        "risks": [
            "The default prototype verification code is a classroom value in configuration. Public registration must be refused in production while that default is still in use. The code itself is not printed here.",
            "A stolen access token remains valid until ACCESS_TOKEN_EXPIRE_MINUTES, which defaults to 60.",
        ],
        "remaining": [
            "Add a real password reset and a change-password action.",
            "Decide whether expired tokens are enough, or whether logout must revoke the token on the server.",
        ],
        "order": "Finish password recovery before any demonstration that depends on a forgotten password. Do not block document work on refresh tokens.",
        "accept": [
            "A valid registration creates the correct role, a wrong verification code is rejected, and a supplier user cannot see another supplier.",
            "A forgotten password can be replaced without editing the database by hand.",
        ],
    },
    {
        "n": 4,
        "title": "Mobile application and navigation",
        "status": "Partially completed",
        "summary": "Login, registration, and the main tabs exist. Several tabs still show sample or preview content.",
        "implemented": [
            "Splash, Login, and Registration. After login the app shows Dashboard, Quality Issues, Suppliers, Documents, and a More menu.",
            "Role-aware navigation. Supplier users do not get internal management actions.",
            "Axios client in mobile/src/services/api.js, with a 401 handler that returns the user to Login.",
            "The API host comes from EXPO_PUBLIC_API_URL, otherwise from the Expo development host. Android emulator fallback is 10.0.2.2.",
            "Loading, empty, and error views are used on the live list screens.",
            "Profile shows the signed-in user. Logout is implemented.",
        ],
        "evidence": [
            "mobile/src/navigation/, mobile/src/screens/Login, Register, Dashboard, Splash, Profile.",
            "package.json scripts: start, android, ios, lint. There is no Jest script.",
            "A phone reached the API on 12 October 2026 in an earlier session. This inspection did not open Expo Go.",
        ],
        "missing": [
            "Documents and Notifications use mock data. AI, SCAR, 8D, FAIR, and corrective-action screens are previews.",
            "Forgot Password, extra languages, biometric sign-in, and password management are coming-soon controls.",
            "No automated mobile screen tests.",
        ],
        "risks": [
            "A reviewer who opens Documents can believe the sample cards are files stored by the API.",
        ],
        "remaining": [
            "Connect Documents to the existing API, then retest Login through Dashboard on a phone.",
        ],
        "order": "The shell is ready. The next mobile change is Phase 7, not a new navigation structure.",
        "accept": [
            "On a phone, a new account can register, sign in, open the dashboard, and reach a real supplier and a real quality issue.",
            "Screens that are not backed by an API say so, and they do not present sample rows as live records.",
        ],
    },
    {
        "n": 5,
        "title": "Supplier management",
        "status": "Completed",
        "summary": "Suppliers can be listed, created, updated, and restricted by role.",
        "implemented": [
            "GET, POST, and PUT /api/suppliers, plus PATCH status.",
            "Search and status filter. Supplier code is unique. Status is ACTIVE, INACTIVE, or SUSPENDED.",
            "Admin and Quality Manager manage suppliers. Other roles have read limits.",
            "A supplier user sees only the supplier linked to their account. Another supplier id returns 404.",
            "The phone list, details, and form call these endpoints through dataService.js.",
        ],
        "evidence": [
            "backend/app/api/routes/suppliers.py, backend/app/core/permissions.py.",
            "backend/tests/test_suppliers.py (9 tests) passed on 23 October 2026. Authorization tests cover supplier isolation.",
        ],
        "missing": [
            "No supplier performance score. That would be a later reporting feature, not a missing CRUD field.",
        ],
        "risks": [
            "None found in the supplier API during this inspection.",
        ],
        "remaining": [
            "No supplier-management task is required before document upload on the phone.",
        ],
        "order": "Use the existing supplier id when a document or a future SCAR is created.",
        "accept": [
            "An internal user can create and update a supplier. A supplier user cannot read or change another company.",
        ],
    },
    {
        "n": 6,
        "title": "Quality issue management",
        "status": "Partially completed",
        "summary": "Issues are real records with status and assignment. Investigation narratives and linked files are not finished on the phone.",
        "implemented": [
            "Create, list, read, and update quality issues. List is paginated and can be filtered by status, severity, supplier, and search text.",
            "Status values: OPEN, UNDER_REVIEW, CONTAINMENT, CORRECTIVE_ACTION, VERIFICATION, CLOSED, REJECTED.",
            "Managers and admins assign a quality engineer. Engineers can edit issues they are allowed to edit.",
            "Each issue stores title, description, part, drawing, material, defect type, quantities, severity, dates, and supplier.",
            "The phone list, details, and form use the API. Dashboard recent issues come from the same data.",
        ],
        "evidence": [
            "backend/app/api/routes/quality_issues.py, backend/app/models/quality_issue.py.",
            "backend/tests/test_quality_issues.py (33 tests) passed on 23 October 2026.",
            "mobile/src/screens/QualityIssues/.",
        ],
        "missing": [
            "There is no separate stored field for containment, root cause, corrective action, or verification notes. The SCAR preview leaves those sections empty.",
            "Issue details still load documents from mock data. The API can already attach a document to a quality_issue_id.",
            "AI analysis and report buttons on the issue screen only show a coming-soon message.",
        ],
        "risks": [
            "Status names such as CORRECTIVE_ACTION describe workflow state. They do not mean a corrective-action report has been saved.",
        ],
        "remaining": [
            "Show the issue's real documents after the phone calls the document API.",
            "Add investigation fields only if SCAR and 8D need them as structured data rather than free text inside those future records.",
        ],
        "order": "Keep the current issue API. Connect documents before designing a second issue form.",
        "accept": [
            "An engineer can create an issue, a manager can assign it, and the status change is rejected for a role that may not make it.",
            "The documents listed on an issue are rows returned by the document API for that issue.",
        ],
    },
    {
        "n": 7,
        "title": "Document management and processing",
        "status": "Partially completed",
        "summary": "The server accepts, stores, extracts, and can OCR files. The phone does not upload or display those files.",
        "implemented": [
            "Eight extensions in five families: pdf; xlsx and xls; docx; jpg, jpeg, and png; csv.",
            "The extension, declared type, and magic bytes must agree. Renamed programs and macro-enabled Office files are rejected.",
            "Default size limit is 25 MB. There is no fixed maximum number of documents.",
            "Files are stored under backend/storage/documents/year/month. The database stores metadata and a storage key, not the file bytes.",
            "Fifteen document categories, from inspection reports and certificates to photographs and OTHER.",
            "After upload, a FastAPI background task extracts text. PDF uses PyMuPDF, with PaddleOCR when a page has too little text. Excel uses pandas, Word uses python-docx, images use OCR, and CSV is read as a table.",
            "Clients can list, filter, download, archive, soft-delete (admin), reprocess, and read the extraction. Supplier users see only their supplier's files.",
        ],
        "evidence": [
            "backend/app/api/routes/documents.py, backend/app/services/documents/file_types.py, processing services, and migration 0002.",
            "Passed on 23 October 2026: test_documents_api.py (21), test_documents_upload.py (33), test_documents_validation.py (35), test_documents_processing.py (35), test_documents_permissions.py (13), test_storage.py (16), test_ocr_real.py (3).",
            "The real OCR test reads a PNG. Paddle warned that ccache is not installed. The test still passed.",
        ],
        "missing": [
            "mobile/src/services/dataService.js getDocuments filters mockDocuments. The comment in that file still says documents have no backend.",
            "The Upload Document button calls showComingSoon and says upload arrives in Phase 3.",
            "expo-document-picker, expo-image-picker, expo-file-system, and expo-sharing are installed and are not used for upload.",
            "There is no screen to correct extracted text. Reprocess replaces the previous extraction; it is not a manual edit.",
        ],
        "risks": [
            "docs/ROADMAP.md Phase 3 is marked Planned. A reader of that file will underestimate the backend.",
            "OCR model download on a first real scan was not repeated for this report. The automated PNG OCR test did run.",
        ],
        "remaining": [
            "Point the Documents screen and the issue document list at /api/documents.",
            "Upload with the existing pickers, then poll processing status and show extraction text and failures.",
        ],
        "order": "This is the next implementation phase. The API already exists, so the work is in the phone and in the stale comment in dataService.js.",
        "accept": [
            "A supported file uploaded from the phone appears in PostgreSQL and on disk, an unsupported file is rejected, and an authorised user can download the original.",
            "A scanned page returns OCR text or a visible failure, and the phone shows that state.",
        ],
    },
    {
        "n": 8,
        "title": "AI-assisted quality analysis",
        "status": "Not started",
        "summary": "The analysis screen is a preview. No model is called and no analysis is stored.",
        "implemented": [
            "mobile/src/screens/AIAnalysis/AIAnalysisScreen.js explains a future screen. Its action uses showComingSoon.",
            "The issue details screen has an AI analysis button that also uses showComingSoon.",
        ],
        "evidence": [
            "No AI, embedding, pgvector, spaCy, Transformers, or LLM package in backend/requirements.txt.",
            "A repository search found no OpenAI, Celery, Redis, embedding, or LLM implementation under backend/app.",
        ],
        "missing": [
            "No analysis input, no evidence selection, no draft output, no validation, and no human approve or edit flow.",
            "No handling of missing or conflicting measurements, because nothing generates those claims.",
        ],
        "risks": [
            "A preview banner can be mistaken for a generated result. The banner does not save a draft.",
        ],
        "remaining": [
            "After extracted text is visible, define chunks, citations, and a stored draft that a quality engineer can edit.",
            "The model must quote measurements from the extraction. It must not fill gaps with invented numbers.",
        ],
        "order": "Start only after Phase 7 is usable on the phone. Analysis without a visible source document is not reviewable.",
        "accept": [
            "An analysis record cites the document and page or sheet it used, and a reviewer can accept, edit, or reject it.",
            "When the source has no measurement, the draft says the information is missing.",
        ],
    },
    {
        "n": 9,
        "title": "SCAR workflow",
        "status": "Not started",
        "summary": "The SCAR screen lays out sections. It does not create or store a request.",
        "implemented": [
            "mobile/src/screens/SCAR/SCARScreen.js shows issue number, defect, part, supplier, and description when an issue is linked.",
            "Containment, root cause, corrective action, preventive action, and verification are empty sections.",
        ],
        "evidence": [
            "There is no /api/scar route and no scar table.",
            "ReportsScreen.js tells the user that report generation is a later phase and that the screen is a layout preview.",
        ],
        "missing": [
            "No SCAR number, status, supplier response, review, submission, or closure.",
            "Nothing is saved when the screen closes.",
        ],
        "risks": [
            "Linked issue text can look like a completed SCAR during a demonstration.",
        ],
        "remaining": [
            "Add a SCAR record linked to a quality issue and a supplier, with draft, review, and closed states.",
        ],
        "order": "After issues and real documents exist on the phone. AI drafting is optional and must remain reviewable by a person.",
        "accept": [
            "A manager can open a saved SCAR, see who must respond, and close it only after a recorded review.",
        ],
    },
    {
        "n": 10,
        "title": "8D problem-solving workflow",
        "status": "Not started",
        "summary": "D1 to D8 are labels. Only D1 and D2 borrow live issue fields, and nothing is saved.",
        "implemented": [
            "EightDScreen.js lists D1 Team through D8 Closure.",
            "D1 shows the assigned engineer name. D2 shows the issue description. D3 to D8 have no content.",
        ],
        "evidence": [
            "No 8D model, migration, or API.",
            "The screen does not submit a form.",
        ],
        "missing": [
            "No containment action, root-cause record, permanent action, owner, due date, validation, or closure.",
            "No D0 preparation step. The screen starts at D1.",
        ],
        "risks": [
            "The status CORRECTIVE_ACTION on an issue is not an 8D record.",
        ],
        "remaining": [
            "Store each discipline as data, with an owner and a due date where the discipline needs one.",
        ],
        "order": "Can share a report table design with SCAR, but it should not be blocked on the AI phase.",
        "accept": [
            "A saved 8D report reloads D1 to D8 after the app is closed, and an unauthorised role cannot close it.",
        ],
    },
    {
        "n": 11,
        "title": "FAIR workflow",
        "status": "Not started",
        "summary": "The FAIR screen copies part fields from the linked issue. Inspection results are not stored.",
        "implemented": [
            "FAIRScreen.js shows part number, part name, supplier, drawing number, and material from the quality issue.",
            "The banner states that AI-generated FAIR content is not available.",
        ],
        "evidence": [
            "No FAIR model, characteristic table, or export endpoint.",
        ],
        "missing": [
            "No inspection characteristics, measured results, pass or fail, attached evidence, report status, or PDF export.",
        ],
        "risks": [
            "Part fields on the issue are not the same thing as a first-article inspection result.",
        ],
        "remaining": [
            "Add characteristic rows and a status. Attach evidence through the existing document API.",
        ],
        "order": "After document linking works, so a characteristic can point at a file.",
        "accept": [
            "A FAIR can be reopened, each characteristic has a result, and the report can be marked reviewed by a person.",
        ],
    },
    {
        "n": 12,
        "title": "Dashboard and reporting",
        "status": "Partially completed",
        "summary": "The dashboard counts live issues. Report export and notifications are not live.",
        "implemented": [
            "GET /api/dashboard returns supplier counts, open, under-review, critical, closed, and pending-action counts, plus recent issues.",
            "Counts are calculated from PostgreSQL on each request. A supplier user receives that supplier's numbers.",
            "The phone dashboard calls this endpoint.",
            "The Reports tab lists SCAR, 8D, FAIR, and Corrective Action and opens their preview screens.",
        ],
        "evidence": [
            "backend/app/schemas/dashboard.py, backend/app/services/dashboard_service.py.",
            "backend/tests/test_dashboard.py (6 tests) passed on 23 October 2026.",
            "mobile/src/screens/Dashboard/DashboardScreen.js and Reports/ReportsScreen.js.",
        ],
        "missing": [
            "No document processing counts, no supplier score, and no file export.",
            "Notifications are an in-memory sample list in mockData.js. Mark-as-read resets when the app reloads the module.",
            "CorrectiveActionScreen.js collects text locally and its save button says the feature is coming later.",
        ],
        "risks": [
            "Sample notifications mention AI completed and SCAR ready. Those events do not happen.",
        ],
        "remaining": [
            "Either remove sample notifications or back them with a table.",
            "Add document counts to the dashboard after the phone uses the document API.",
        ],
        "order": "Dashboard issue counts are done. Export waits for a real SCAR, 8D, or FAIR record.",
        "accept": [
            "Dashboard numbers match a direct count of the same rows, including the supplier-user limit.",
            "The app does not show a notification for an event the server did not record.",
        ],
    },
    {
        "n": 13,
        "title": "Security and authorization",
        "status": "Partially completed",
        "summary": "The API checks identity, role, and supplier scope. Account recovery and production hardening are open.",
        "implemented": [
            "Protected routes require a valid JWT. The user is loaded from the database on each request, so a deactivated user loses access immediately.",
            "Role checks live in backend/app/core/permissions.py. Hiding a button on the phone is not the security boundary.",
            "Supplier users are limited to their supplier_id.",
            "Upload validation checks size, extension, MIME type, and file signature.",
            "Download checks authorisation and does not reveal the storage path.",
            "CORS is applied only when origins are configured.",
            "Secrets are read from environment variables. Examples use placeholders.",
        ],
        "evidence": [
            "backend/app/api/deps.py, permissions.py, file_types.py, and the authorization and document permission tests, which passed on 23 October 2026.",
        ],
        "missing": [
            "No password reset, no refresh token, no revocation list, and no login rate limit.",
            "No production HTTPS deployment and no tested backup of storage or PostgreSQL.",
        ],
        "risks": [
            "Demo and classroom settings must not be copied into a shared server. This report does not repeat those values.",
        ],
        "remaining": [
            "Add the account-recovery gaps from Phase 3, then lock production configuration before any host is used.",
        ],
        "order": "Password reset is a user-facing gap now. Hosting controls belong with Phase 15.",
        "accept": [
            "Unauthorised and cross-supplier requests in the automated tests fail.",
            "A user can replace a forgotten password, and a production configuration refuses the classroom verification default.",
        ],
    },
    {
        "n": 14,
        "title": "Testing and quality assurance",
        "status": "Partially completed",
        "summary": "The backend suite passed. The phone has no automated tests, and this inspection did not click through Expo.",
        "implemented": [
            "Fifteen pytest modules cover authentication, registration, users, authorization, suppliers, quality issues, dashboard, errors, storage, upload, validation, processing, permissions, document API, and a real OCR PNG.",
            "Tests use a separate database whose name ends with _test. They do not empty the development database.",
        ],
        "evidence": [
            "On 23 October 2026, from backend/, .venv/bin/python -m pytest -q exited 0. pytest --collect-only listed 297 tests. One Paddle warning said ccache is not installed.",
            "mobile/package.json has eslint and prettier scripts. ESLint was not run for this report.",
        ],
        "missing": [
            "No mobile unit tests, no navigation tests, and no end-to-end test from the phone to a saved document.",
            "AI, SCAR, 8D, and FAIR have no tests because the workflows are not implemented.",
        ],
        "risks": [
            "A green backend suite does not prove the Documents tab uploads a file.",
        ],
        "remaining": [
            "After the phone calls the document API, add a client test or a written device checklist and execute it.",
        ],
        "order": "Add tests with each new API. Do not wait for a single final test phase.",
        "accept": [
            "Backend pytest passes, and a recorded phone pass covers login, an issue, a supported upload, a rejected upload, and role limits.",
        ],
    },
    {
        "n": 15,
        "title": "Deployment and final delivery",
        "status": "Partially completed",
        "summary": "Local setup and written manuals exist. The system is not deployed.",
        "implemented": [
            "Environment examples, Alembic migrations, database/setup.sh, and README files for local setup.",
            "The phone can be pointed at an API URL. Expo Go is the documented way to run it.",
            "Project documentation includes docs/API.md, docs/ARCHITECTURE.md, docs/MOBILE_UI.md, and the separate complete_manual.pdf.",
            "Uploaded files already use a local directory that survives an API restart.",
        ],
        "evidence": [
            "backend/.env.example, mobile/.env.example, database/setup.sh, docs/.",
            "No Dockerfile, no deployment workflow, and no production host were found.",
        ],
        "missing": [
            "No hosted API, no managed database, no backup job, no HTTPS certificate, and no app-store or installable build.",
            "docs/ROADMAP.md is stale and should not be the hand-in status page.",
        ],
        "risks": [
            "An installable phone app still needs a reachable API. The build does not contain the server.",
        ],
        "remaining": [
            "Choose a host only after the phone can use documents. Until then, local Expo Go is the demonstration path.",
        ],
        "order": "Last. Deploying the current phone build would still ship mock documents and preview reports.",
        "accept": [
            "A clean machine can follow the manual, migrations apply, the health check passes, and a backup of the database and storage directory can be restored.",
        ],
    },
]


TASKS = [
    ("MOB-01", "Connect the Documents screen to GET /api/documents instead of mockDocuments.", "High", "Document API", "The list matches authorised rows from PostgreSQL, including empty and error states."),
    ("MOB-02", "Upload a file with the existing document and image pickers to POST /api/documents/upload.", "High", "MOB-01", "A PDF, spreadsheet, Word file, image, and CSV can be uploaded. A rejected type shows the API error."),
    ("MOB-03", "Show processing status, failure text, and the extraction on the phone.", "High", "MOB-02", "A completed extraction is readable. A failed job can be sent to the reprocess endpoint."),
    ("ISS-01", "On an issue, list documents returned for that quality_issue_id.", "High", "MOB-01", "Sample document cards are no longer shown as the issue evidence."),
    ("AUTH-01", "Replace Forgot Password with a working reset that an administrator or the account owner can complete.", "High", "Auth API", "The old password stops working and the new one signs in. The reset value is not written into the app."),
    ("AUTH-02", "Let a signed-in user change their own password.", "High", "AUTH-01", "The current password is checked, and the new password follows the existing strength rules."),
    ("AI-01", "Add a stored analysis that cites extracted text and can be edited by a quality engineer.", "High", "MOB-03", "The draft names its source document. Missing measurements stay missing."),
    ("SCAR-01", "Add a SCAR record, API, and phone form linked to an issue and a supplier.", "High", "Phase 6", "Closing and reopening the app restores the SCAR. Status changes obey role rules."),
    ("E8D-01", "Store D1 to D8 with owners and due dates where a step needs them.", "High", "Phase 6", "A saved 8D report reloads every discipline that was entered."),
    ("FAIR-01", "Store FAIR characteristics, results, and links to uploaded evidence.", "High", "MOB-03", "Each characteristic has a result, and a person can mark the report reviewed."),
    ("SEC-01", "Keep the classroom registration default out of any shared or production configuration.", "High", "Deployment", "Production startup refuses public registration while the default verification code is unchanged."),
    ("AUTH-03", "Add refresh tokens or an explicit revocation list if logout must invalidate a token immediately.", "Medium", "Auth API", "A logged-out token is rejected, or the report records that expiry-only logout is accepted."),
    ("AUTH-04", "Limit repeated login attempts.", "Medium", "Auth API", "A burst of failed logins is rejected without locking out a documented test account forever."),
    ("DOC-01", "Provide a way to review extracted text without pretending the model interpreted it.", "Medium", "MOB-03", "The screen labels the text as extraction, and reprocess is available after a bad read."),
    ("NTF-01", "Remove sample notifications or store real events.", "Medium", "Dashboard", "The phone never announces an AI result or a SCAR that was not saved."),
    ("DASH-01", "Add document processing counts to the dashboard.", "Medium", "MOB-01", "Pending, completed, and failed counts match the documents the user is allowed to see."),
    ("TEST-01", "Execute a phone checklist for login, issues, upload, rejection, and supplier isolation.", "Medium", "MOB-02", "The checklist is filled from a real device session, not from the backend tests alone."),
    ("SEC-02", "Set production CORS, HTTPS, and secret handling before hosting.", "Medium", "Phase 15", "The hosted API is not on --reload, and example secrets are not the live values."),
    ("ISS-02", "Store containment, root cause, and action notes if SCAR and 8D will not own those fields.", "Medium", "SCAR-01", "The chosen record reloads the narrative. The same fact is not saved in two conflicting places."),
    ("RPT-01", "Export a reviewed SCAR, 8D, or FAIR file.", "Low", "SCAR-01", "The export matches the saved, reviewed record and is not labelled as approved before review."),
    ("DEP-01", "Select hosting, backups, and an installable build after the phone uses live documents.", "Low", "SEC-02", "A second machine can reach the API, and a backup restore is tried once."),
    ("SET-01", "Remove or implement the settings placeholders for language and biometrics.", "Low", "Phase 4", "A control either works or is absent. It does not offer a feature the API cannot do."),
    ("ROAD-01", "Update docs/ROADMAP.md so Phase 3 matches the document API that already exists.", "Low", "None", "A new reader can tell backend document processing from the unfinished phone upload."),
]


def h1(text):
    return P(e(text), "h1")


def h2(text):
    return P(e(text), "h2")


def h3(text):
    return P(e(text), "h3")


def build():
    story = []
    story.append(NextPageTemplate("body"))
    story.append(Spacer(1, 96 * mm))
    story.append(P("Phase status report 1.0", "subtitle"))
    story.append(Spacer(1, 2 * mm))
    story.append(P("Prepared 23 October 2026", "center"))
    story.append(P("Application 0.3.0, from mobile/package.json", "center"))
    story.append(P("Audience: students, supervisors, and developers continuing this project", "center"))
    story.append(Spacer(1, 4 * mm))
    story.extend(
        note(
            "This report describes the repository inspected on 23 October 2026. "
            "A phase is Completed only when the listed behaviour exists and the available tests or code support it. "
            "Preview screens are not treated as finished workflows. No passwords, tokens, or private environment values are included.",
            "warn",
        )
    )
    story.append(PageBreak())

    story.append(h1("Contents"))
    toc = TableOfContents()
    toc.levelStyles = [STYLES["toc1"], STYLES["toc2"]]
    story.append(toc)
    story.append(PageBreak())

    story.append(h1("1. Project overview"))
    story.append(P(
        "SQP-DAS is a college prototype for supplier quality work. A phone application, built with React Native and Expo, "
        "talks to a Python FastAPI service. The service stores users, suppliers, and quality issues in PostgreSQL. "
        "It can also store uploaded files on disk and extract their text."
    ))
    story.append(P(
        "The intended end state is larger than the code today. A supplier file would be stored, read, and used as evidence "
        "for a draft SCAR, 8D, or FAIR report. A quality engineer would check that draft before anyone treated it as approved. "
        "The draft step is not built. The phone can already manage suppliers and quality issues for real, and the server can already process documents."
    ))
    story.append(h2("How a request moves"))
    story.append(P(
        "The phone never opens PostgreSQL. It sends HTTP to FastAPI. FastAPI checks the token, applies the role rules, "
        "and reads or writes the database. For an upload, the file bytes go to local storage and a background task in the same API process extracts the text."
    ))
    story.extend(code(
        "Android or iOS app (Expo)\n"
        "        |  HTTP, JSON, Bearer token\n"
        "        v\n"
        "FastAPI on port 8000\n"
        "        |\n"
        "        +-- PostgreSQL   users, suppliers, issues, document rows\n"
        "        +-- Local folder backend/storage/documents\n"
        "        +-- In-process extraction  PyMuPDF, pandas, python-docx, PaddleOCR\n"
        "\n"
        "Not running: embeddings, vector search, LLM, Redis, Celery, hosted deployment"
    ))
    story.append(caption("Figure 1. Working architecture. The last line is planned work, not an installed service."))

    story.append(h1("2. Objectives and scope"))
    story.append(P("The project is meant to help a manufacturing team keep supplier quality evidence in one place and prepare a formal response."))
    story.append(bullets([
        "Record suppliers and the defects found in their parts.",
        "Keep inspection files with the issue they support.",
        "Read text and tables out of those files, including a scanned page.",
        "Later, draft a SCAR, 8D, or FAIR from that evidence and require a person to review it.",
        "Show each role only the records they are allowed to see.",
    ]))
    story.append(P(
        "In scope today: local Expo app, FastAPI, PostgreSQL, four roles, supplier and issue management, and server-side document processing. "
        "Out of scope until a later phase: model calls, generated reports, notification delivery, and a public deployment."
    ))

    story.append(h1("3. Technology stack and architecture"))
    story.append(table(
        ["Area", "Technology", "Role in this project"],
        [
            ["Phone", "React Native 0.86.3, Expo ~57, React 19.2.3", "Screens and navigation"],
            ["Phone data", "Axios, expo-secure-store", "API calls and token storage"],
            ["API", "FastAPI, Uvicorn, Pydantic", "HTTP service and validation"],
            ["Data", "PostgreSQL, SQLAlchemy, Alembic, psycopg", "Tables and migrations"],
            ["Files", "PyMuPDF, pandas, openpyxl, xlrd, python-docx, Pillow", "Extraction"],
            ["OCR", "PaddleOCR and PaddlePaddle, Python below 3.14", "Scanned pages and images"],
            ["Security", "PyJWT, bcrypt", "Access tokens and password hashes"],
        ],
        [28 * mm, 78 * mm, CONTENT_W - 106 * mm],
    ))
    story.append(caption("Table 1. Technologies found in the dependency files. Versions follow the installed constraints."))
    story.append(P(
        "Redis, Celery, pgvector, spaCy, Transformers, and an external language-model client are not dependencies. "
        "They must not be described as installed. Document jobs use FastAPI BackgroundTasks, not a separate worker."
    ))
    story.append(h2("Repository roadmap compared with this report"))
    story.append(P(
        "docs/ROADMAP.md uses five phases. It marks setup and authentication as done, and documents, AI, and report generation as planned. "
        "That document is behind the code. The backend document routes, extraction, OCR, and their tests exist. The phone upload does not. "
        "This report uses fifteen phases so the unfinished phone work, the unfinished reports, and deployment are visible separately."
    ))

    story.append(h1("4. Existing implementation summary"))
    story.append(bullets([
        "Authentication, registration, four roles, and admin-only user management are implemented and covered by tests.",
        "Suppliers and quality issues are implemented on the API and on the phone.",
        "The dashboard counts live issue and supplier rows.",
        "Document upload, storage, extraction, OCR, download, and reprocess are implemented on the API and covered by tests.",
        "The phone Documents tab and Notifications tab still use sample data.",
        "AI analysis, SCAR, 8D, FAIR, and corrective-action save are previews.",
        "The first administrator is created only by the development bootstrap command. Seed data does not create a password.",
    ]))
    story.extend(note(
        "On 23 October 2026 the backend test command exited 0. Collection listed 297 tests. "
        "This inspection did not tap through Expo Go, did not run ESLint, and did not start a new API process.",
        "ok",
    ))

    story.append(h1("5. Development phase overview"))
    story.append(P(
        "Each phase has one status. Completed means the phase's required behaviour is present and supported by code and, where tests exist, by the 23 October 2026 run. "
        "Partially completed means a useful part works and an important part does not. Not started means only a preview or nothing was found."
    ))
    overview = [[str(p["n"]), p["title"], p["status"], p["summary"]] for p in PHASES]
    story.append(table(
        ["No.", "Phase", "Status", "In one sentence"],
        overview,
        [12 * mm, 52 * mm, 32 * mm, CONTENT_W - 96 * mm],
        status_col=2,
    ))
    story.append(caption("Table 2. Status of all 15 phases after source inspection and the backend test run."))

    story.append(h1("6. Detailed phase reports"))
    for phase in PHASES:
        story.append(CondPageBreak(45 * mm))
        story.append(h2(f"Phase {phase['n']}. {phase['title']}"))
        story.append(P(f"<b>Status: {e(phase['status'])}.</b> {e(phase['summary'])}"))
        story.append(h3("Implemented"))
        story.append(bullets(phase["implemented"]))
        story.append(h3("Evidence"))
        story.append(bullets(phase["evidence"]))
        story.append(h3("Missing or incomplete"))
        story.append(bullets(phase["missing"]))
        story.append(h3("Risks and dependencies"))
        story.append(bullets(phase["risks"]))
        story.append(h3("Remaining tasks"))
        story.append(bullets(phase["remaining"]))
        story.append(h3("Suggested order"))
        story.append(P(phase["order"]))
        story.append(h3("Acceptance criteria"))
        story.append(bullets(phase["accept"]))

    def phases_with(status):
        return [p for p in PHASES if p["status"] == status]

    story.append(h1("7. Completed functionality"))
    story.append(P("These phases meet the acceptance bar used in this report."))
    for phase in phases_with("Completed"):
        story.append(P(f"<b>Phase {phase['n']}. {e(phase['title'])}.</b> {e(phase['summary'])}"))
    story.append(P(
        "Inside the partial phases, these pieces also work: JWT login and registration, role checks, issue CRUD and assignment, "
        "server-side upload and extraction, and live dashboard counts. They are not listed as completed phases because each of those phases still has a required gap."
    ))

    story.append(h1("8. Partially completed functionality"))
    for phase in phases_with("Partially completed"):
        story.append(P(f"<b>Phase {phase['n']}. {e(phase['title'])}.</b> {e(phase['missing'][0])}"))

    story.append(h1("9. Missing and not-started functionality"))
    story.append(P("No meaningful analysis or report workflow was found. Preview screens only arrange labels and, in a few places, copy fields from a quality issue."))
    for phase in phases_with("Not started"):
        story.append(P(f"<b>Phase {phase['n']}. {e(phase['title'])}.</b> {e(phase['summary'])}"))
    story.append(P("There is no blocked phase. The next work does not depend on a missing compiler, database, or unpaid service."))

    story.append(h1("10. Blockers, risks, and dependencies"))
    story.append(P("<b>Blocked phases: 0.</b> Nothing is waiting on an absent tool. The limits below are sequencing and product risk."))
    story.append(bullets([
        "Phone document upload depends on the API that already exists. AI and FAIR evidence should wait for that upload.",
        "SCAR and 8D can be saved as forms before any model exists. A generated draft must not be the only way to enter them.",
        "Sample notifications and the Documents mock can mislead a demonstration.",
        "docs/ROADMAP.md understates the backend. This report should be preferred for status.",
        "Password recovery is a real gap: a forgotten password cannot be restored from the hash.",
        "The classroom registration default must stay out of a shared server.",
    ]))
    story.append(h2("Dependency flow"))
    story.extend(code(
        "Setup and database\n"
        "        |\n"
        "        v\n"
        "Auth, suppliers, issues, dashboard counts     (in place)\n"
        "        |\n"
        "        v\n"
        "Phone uses the document API                    (next)\n"
        "        |\n"
        "        +-- AI drafts with citations           (later)\n"
        "        +-- SCAR, 8D, FAIR records             (later)\n"
        "                    |\n"
        "                    v\n"
        "            Export, then hosting"
    ))
    story.append(caption("Figure 2. Recommended order. Arrows are dependencies, not a claim that the lower boxes exist."))

    story.append(h1("11. Pending-work checklist"))
    story.append(P("Task identifiers are stable labels for later work. They are not ticket numbers in an external tracker."))
    task_rows = [list(task) for task in TASKS]
    story.append(table(
        ["Task ID", "Task", "Priority", "Dependency", "Acceptance criteria"],
        task_rows,
        [18 * mm, 46 * mm, 16 * mm, 24 * mm, CONTENT_W - 104 * mm],
    ))
    story.append(caption("Table 3. Remaining work found in the inspection. Completed phases have no rows."))

    story.append(h1("12. Recommended implementation roadmap"))
    story.append(h2("1. Phone documents"))
    story.append(P(
        "Change mobile/src/services/dataService.js and mobile/src/screens/Documents/DocumentsScreen.js. "
        "Use the endpoints already listed for documents. Keep using expo-document-picker and expo-image-picker. "
        "No new table is required. Extend backend/tests only if the phone needs a response field the API does not return. "
        "Verify with MOB-01, MOB-02, MOB-03, and ISS-01 on a device."
    ))
    story.append(h2("2. Account recovery"))
    story.append(P(
        "Add a change-password route beside the current auth routes, then a reset path that does not reveal whether an email exists more than the current login errors do. "
        "Write tests next to test_auth.py. This can proceed in parallel with the phone upload."
    ))
    story.append(h2("3. Saved quality reports"))
    story.append(P(
        "Add one migration for SCAR, 8D, and FAIR when those forms are specified. Prefer extending the current issue and document foreign keys. "
        "Replace the preview screens' empty sections with saved fields. Do not require an LLM to save a form."
    ))
    story.append(h2("4. Cited AI drafts"))
    story.append(P(
        "Add a draft table that points at a document extraction and a report. Call a model only through a service that records the source text it was given. "
        "If no model credential is configured, the rest of the app must still run."
    ))
    story.append(h2("5. Notifications, export, and hosting"))
    story.append(P(
        "Replace mock notifications after real events exist. Export a reviewed report after the record exists. "
        "Choose a host, HTTPS, backups, and an installable build last. Update docs/ROADMAP.md as soon as the phone upload lands, so the written status matches the code."
    ))

    story.append(h1("13. Testing and verification status"))
    story.append(table(
        ["Check", "State on 23 October 2026"],
        [
            ["Backend pytest, 297 collected tests", "Passed. Exit code 0. One Paddle ccache warning."],
            ["Auth, registration, users, authorization", "Included in the passing run."],
            ["Suppliers, quality issues, dashboard", "Included in the passing run."],
            ["Upload, validation, storage, processing, OCR PNG", "Included in the passing run."],
            ["Mobile ESLint", "Not run for this report."],
            ["Expo Go login and navigation", "Not repeated for this report."],
            ["Phone upload", "Not available to test. The button does not call the API."],
            ["AI, SCAR, 8D, FAIR behaviour", "No implementation to execute."],
            ["Deployment", "No host to verify."],
        ],
        [78 * mm, CONTENT_W - 78 * mm],
    ))
    story.append(caption("Table 4. What was executed for this report, and what was only inspected."))
    story.append(P("Command used, from the backend directory, with the project virtual environment:"))
    story.extend(code(".venv/bin/python -m pytest -q"))
    story.append(P(
        "A passing backend suite is evidence for the API phases. It is not evidence that a phone button is wired. "
        "Where a screen only calls showComingSoon, this report does not mark that feature verified."
    ))

    counts = {}
    for phase in PHASES:
        counts[phase["status"]] = counts.get(phase["status"], 0) + 1
    total = len(PHASES)
    completed = counts.get("Completed", 0)
    partial = counts.get("Partially completed", 0)
    not_started = counts.get("Not started", 0)
    blocked = counts.get("Blocked", 0)
    needs = counts.get("Needs verification", 0)
    high = sum(1 for t in TASKS if t[2] == "High")
    medium = sum(1 for t in TASKS if t[2] == "Medium")
    low = sum(1 for t in TASKS if t[2] == "Low")

    story.append(h1("14. Overall progress summary"))
    story.append(P(
        "Progress is the number of phases marked Completed divided by 15. A partial phase counts as not complete. "
        "The percentage is a phase count, not hours. Document processing on the server is a large piece of work sitting inside a partial phase, so the effort completed is greater than the phase percentage alone."
    ))
    story.append(table(
        ["Measure", "Count", "Share of 15 phases"],
        [
            ["Phases documented", str(total), "100%"],
            ["Completed", str(completed), f"{completed / total * 100:.1f}%"],
            ["Partially completed", str(partial), f"{partial / total * 100:.1f}%"],
            ["Not started", str(not_started), f"{not_started / total * 100:.1f}%"],
            ["Blocked", str(blocked), f"{blocked / total * 100:.1f}%"],
            ["Needs verification", str(needs), f"{needs / total * 100:.1f}%"],
        ],
        [70 * mm, 30 * mm, CONTENT_W - 100 * mm],
    ))
    story.append(caption("Table 5. Phase-count progress. Partial and unverified phases are not counted as complete."))
    story.append(table(
        ["Priority", "Pending tasks"],
        [
            ["High", str(high)],
            ["Medium", str(medium)],
            ["Low", str(low)],
            ["Total", str(len(TASKS))],
        ],
        [70 * mm, CONTENT_W - 70 * mm],
    ))
    story.append(caption("Table 6. Pending tasks in Table 3, by priority."))
    story.append(P(
        f"Completed phases are {', '.join(str(p['n']) for p in phases_with('Completed'))}. "
        f"Not started phases are {', '.join(str(p['n']) for p in phases_with('Not started'))}. "
        "The other phases are partially completed."
    ))

    story.append(h1("15. Final completion checklist"))
    story.append(table(
        ["Done when", "Expected result"],
        [
            ["Phone documents are live", "Upload, list, download, and extraction use the API."],
            ["A forgotten password can be replaced", "No one edits the password hash by hand."],
            ["An issue shows its own files", "No mock document cards remain on that screen."],
            ["SCAR, 8D, and FAIR reload after restart", "Each has a saved status and a human review step."],
            ["An AI draft cites a source", "Missing facts stay missing. A person can edit the draft."],
            ["Sample notifications are gone or real", "The list matches stored events."],
            ["Phone checklist has been executed", "The result is written down, separate from pytest."],
            ["Roadmap matches the code", "Backend extraction is not described as only planned."],
            ["A host is optional and later", "Local demonstration still works without that host."],
        ],
        [62 * mm, CONTENT_W - 62 * mm],
    ))
    story.append(caption("Table 7. The project is complete for its full objective only when these rows are true."))

    story.append(h1("16. Appendix. Source files"))
    story.append(table(
        ["Path", "Why it matters"],
        [
            ["backend/app/main.py", "Application startup, CORS, upload size, routers."],
            ["backend/app/api/routes/", "Auth, users, suppliers, issues, documents, dashboard, health."],
            ["backend/app/models/", "The five tables and the controlled values."],
            ["backend/app/core/permissions.py", "Role rules enforced on the server."],
            ["backend/app/services/documents/", "Validation, storage, extraction, and OCR."],
            ["backend/alembic/versions/", "Migrations 0001, 0002, and 0003."],
            ["backend/tests/", "297 tests executed for this report."],
            ["mobile/src/services/dataService.js", "Live API calls, plus mock documents and notifications."],
            ["mobile/src/services/authService.js", "Login, registration, and the current user."],
            ["mobile/src/screens/Documents/", "Upload button is still a coming-soon action."],
            ["mobile/src/screens/AIAnalysis/", "Preview only."],
            ["mobile/src/screens/SCAR, EightD, FAIR/", "Layout previews. EightD is the folder name for the 8D screen."],
            ["mobile/src/utils/comingSoon.js", "Shared message for features that are not built."],
            ["docs/ROADMAP.md", "Older five-phase plan. Phase 3 there is stale."],
            ["docs/API.md and docs/ARCHITECTURE.md", "Written API and architecture notes. Confirm them against the routes before relying on them."],
        ],
        [68 * mm, CONTENT_W - 68 * mm],
    ))
    story.append(caption("Table 8. Files used to decide the status in this report."))
    story.append(P(
        "End of the phase status report. Application 0.3.0. Report 1.0, prepared 23 October 2026 from the source and from the backend test run on that date."
    ))
    return story


def main():
    doc = PhaseDoc(
        OUT,
        pagesize=A4,
        title="SQP-DAS phase status report",
        author="SQP-DAS project documentation",
    )
    frame = Frame(LEFT, BOTTOM, CONTENT_W, PAGE_H - TOP - BOTTOM, id="body")
    doc.addPageTemplates(
        [
            PageTemplate(id="cover", frames=[frame], onPage=draw_cover),
            PageTemplate(id="body", frames=[frame], onPage=draw_page),
        ]
    )
    doc.multiBuild(build())


if __name__ == "__main__":
    main()
