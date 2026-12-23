"""Build complete_manual.pdf from the inspected SQP-DAS repository.

Run with a Python that has ReportLab installed. This script does not change
the application. It writes only the PDF at the repository root.
"""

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

OUT = "/Users/binil/Athul/AI-Powered-SQP-DAS/complete_manual.pdf"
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
RULE = colors.HexColor("#DCE1E8")
ROW = colors.HexColor("#F4F7FB")
CODE_BG = colors.HexColor("#F7F8FA")
WARN_BG = colors.HexColor("#FFF6E8")
WARN_FG = colors.HexColor("#9A5B00")
OK_BG = colors.HexColor("#E7F6EC")
INFO_BG = colors.HexColor("#E7EFF9")


def S(name, **kw):
    base = dict(fontName="Times-Roman", fontSize=10.5, leading=14, textColor=CHARCOAL, alignment=TA_JUSTIFY)
    base.update(kw)
    return ParagraphStyle(name, **base)


STYLES = {
    "title": S("title", fontName="Times-Bold", fontSize=22, leading=26, alignment=TA_CENTER, textColor=NAVY_DARK),
    "subtitle": S("subtitle", fontName="Times-Bold", fontSize=13, leading=17, alignment=TA_CENTER, textColor=CHARCOAL),
    "center": S("center", alignment=TA_CENTER, textColor=SLATE),
    "h1": S("h1", fontName="Times-Bold", fontSize=16, leading=20, alignment=TA_LEFT, textColor=NAVY_DARK, spaceBefore=0, spaceAfter=8),
    "h2": S("h2", fontName="Times-Bold", fontSize=12.5, leading=16, alignment=TA_LEFT, textColor=NAVY, spaceBefore=10, spaceAfter=4),
    "h3": S("h3", fontName="Times-Bold", fontSize=11, leading=14, alignment=TA_LEFT, textColor=CHARCOAL, spaceBefore=8, spaceAfter=3),
    "body": S("body", spaceAfter=6),
    "bullet": S("bullet", alignment=TA_LEFT, leftIndent=2, spaceAfter=1),
    "th": S("th", fontName="Times-Bold", fontSize=8, leading=10, alignment=TA_LEFT, textColor=colors.white),
    "td": S("td", fontName="Times-Roman", fontSize=8, leading=10, alignment=TA_LEFT),
    "code": S("code", fontName="Courier", fontSize=8, leading=10.5, alignment=TA_LEFT, textColor=CHARCOAL),
    "caption": S("caption", fontName="Times-Italic", fontSize=8.5, leading=11, alignment=TA_LEFT, textColor=SLATE, spaceBefore=2, spaceAfter=8),
    "warn": S("warn", fontName="Times-Roman", fontSize=9.5, leading=12.5, alignment=TA_LEFT, textColor=CHARCOAL),
    "footer": S("footer", fontName="Times-Roman", fontSize=8, leading=10, alignment=TA_CENTER, textColor=SLATE),
    "toc1": S("toc1", fontName="Times-Bold", fontSize=11, leading=16, alignment=TA_LEFT),
    "toc2": S("toc2", fontName="Times-Roman", fontSize=10, leading=13, alignment=TA_LEFT, leftIndent=12),
}


class ManualDoc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        name = flowable.style.name
        text = flowable.getPlainText()
        if text == "Contents":
            return
        if name == "h1":
            key = f"h1-{self.page}-{text[:40]}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=0, closed=False)
            self.notify("TOCEntry", (0, text, self.page))
        elif name == "h2":
            key = f"h2-{self.page}-{text[:40]}"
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
        canvas.drawString(LEFT, PAGE_H - 6.5 * mm, "SQP-DAS  ·  Complete Project Manual")
        canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 6.5 * mm, "Version 1.0")
        canvas.setFillColor(NAVY)
        canvas.rect(0, 0, PAGE_W, 9 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Times-Roman", 8)
        canvas.drawString(LEFT, 3.5 * mm, "Manual 1.0  ·  12 October 2026  ·  Application 0.3.0")
        canvas.drawRightString(PAGE_W - RIGHT, 3.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def draw_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY_DARK)
    canvas.rect(0, PAGE_H - 78 * mm, PAGE_W, 78 * mm, fill=1, stroke=0)
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H - 82 * mm, PAGE_W, 4 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Times-Bold", 11)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H - 22 * mm, "COLLEGE PROJECT REFERENCE")
    canvas.setFont("Times-Bold", 18)
    text = canvas.beginText()
    text.setTextOrigin(18 * mm, PAGE_H - 36 * mm)
    text.setFont("Times-Bold", 16)
    text.setFillColor(colors.white)
    for line in (
        "AI-POWERED SUPPLIER QUALITY",
        "RESPONSE AND DOCUMENT",
        "AUTOMATION SYSTEM",
    ):
        text.textLine(line)
    canvas.drawText(text)
    canvas.setFont("Times-Roman", 11)
    canvas.drawString(18 * mm, PAGE_H - 68 * mm, "Complete Project Installation, Architecture,")
    canvas.drawString(18 * mm, PAGE_H - 74 * mm, "Technology and User Manual")
    canvas.restoreState()


def P(text, style="body"):
    return Paragraph(text, STYLES[style])


def bullets(items):
    flow = []
    for item in items:
        flow.append(ListItem(P(item, "bullet"), leftIndent=12, bulletColor=NAVY))
    return ListFlowable(flow, bulletType="bullet", start="•", leftIndent=14, bulletFontName="Times-Roman", bulletFontSize=10, spaceBefore=2, spaceAfter=6)


def code(text):
    safe = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
        .replace(" ", "&nbsp;")
    )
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
            ]
        )
    )
    return KeepTogether([Spacer(1, 3), inner, Spacer(1, 8)])


def note(text, kind="warn"):
    bg = WARN_BG if kind == "warn" else INFO_BG if kind == "info" else OK_BG
    label = "Warning. " if kind == "warn" else "Note. " if kind == "info" else "Status. "
    cell = Paragraph(f"<b>{label}</b>{text}", STYLES["warn"])
    box = Table([[cell]], colWidths=[CONTENT_W])
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("BOX", (0, 0), (-1, -1), 0.6, WARN_FG if kind == "warn" else NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return KeepTogether([Spacer(1, 3), box, Spacer(1, 8)])


def table(headers, rows, widths):
    head = [Paragraph(h, STYLES["th"]) for h in headers]
    data = [head]
    for row in rows:
        data.append([Paragraph(str(c), STYLES["td"]) for c in row])
    tbl = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.3, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ROW))
    tbl.setStyle(TableStyle(style))
    return tbl


def h1(text):
    return KeepTogether([CondPageBreak(90), P(text, "h1")])


def h2(text):
    return KeepTogether([CondPageBreak(70), P(text, "h2")])


def caption(text):
    return P(text, "caption")


W = CONTENT_W
story = []


def add(*flowables):
    story.extend(flowables)


# --- cover ---
add(
    Spacer(1, 78 * mm),
    P("Document version 1.0", "subtitle"),
    Spacer(1, 4),
    P("Prepared 12 October 2026", "center"),
    P("Application version 0.3.0, taken from mobile/package.json, mobile/app.json and backend/.env.example", "center"),
    Spacer(1, 8),
    P("Audience: beginners, students, project evaluators, developers and teachers", "center"),
    Spacer(1, 10),
    note(
        "This manual describes the repository as inspected on 12 October 2026. "
        "The root README and docs/ROADMAP.md still say document processing is only planned. "
        "The backend code has since implemented upload, storage, extraction and OCR. "
        "The mobile app still shows sample documents and does not upload files to that API. "
        "AI analysis and generated SCAR, 8D and FAIR reports are not operational.",
        "info",
    ),
    P(
        "Sensitive values such as database passwords and the JWT signing key are shown only as placeholders. "
        "Do not commit a real backend/.env or mobile/.env file.",
        "body",
    ),
    NextPageTemplate("body"),
    PageBreak(),
)

toc = TableOfContents()
toc.levelStyles = [STYLES["toc1"], STYLES["toc2"]]
add(P("Contents", "h1"), toc, PageBreak())

# ========== 1 ==========
add(h1("1. Project overview"))
add(P(
    "The full name of this project is the AI-Powered Supplier Quality Response and Document Automation System. "
    "In the repository and on the phone it is also called SQP-DAS and Supplier Quality AI. "
    "It is a college prototype: a mobile application plus a web API and a PostgreSQL database."
))
add(h2("1.1 The problem"))
add(P(
    "A manufacturing company buys parts from many suppliers. When a part is the wrong size, cracked, or made from the wrong material, "
    "a quality engineer records a quality issue. The evidence often arrives as a PDF inspection report, an Excel sheet of measurements, "
    "a Word letter, a photograph, or a CSV file. Today those files are easy to lose, and writing a formal reply to the supplier takes time."
))
add(h2("1.2 What the application is meant to do"))
add(P(
    "The intended finished system stores the supplier and the issue, stores the evidence file, reads the text and tables out of that file, "
    "and later drafts a formal quality report. A person still has to check the draft before it is treated as approved. "
    "The application must not invent a measurement, a root cause, or a test result."
))
add(P("A simple example of the intended path:"))
add(bullets([
    "ABC Manufacturing sends an inspection report for a bearing housing.",
    "A quality engineer records the issue and uploads the PDF.",
    "The server stores the file and extracts the readable text. A scanned page can be read with OCR.",
    "In a later phase, that text would be used to draft a SCAR or 8D report.",
    "The engineer reads the draft, corrects it, and only then is it an approved report.",
]))
add(h2("1.3 What works now"))
add(table(
    ["Area", "Status", "What a user can do today"],
    [
        ["Login, registration, roles", "Implemented and verified by automated tests", "Sign in, create an engineer or supplier account, and sign out."],
        ["Suppliers, issues, dashboard, users", "Implemented and verified by automated tests", "Create and review records according to role. The phone calls the real API."],
        ["Document upload and extraction", "Implemented on the server. Not connected in the phone app.", "Call the API or Swagger to upload a file. The Documents tab still shows sample cards."],
        ["OCR", "Implemented on the server when PaddleOCR is installed", "Scanned PDF pages and images can be read. The phone does not show the extracted text."],
        ["AI analysis, SCAR, 8D, FAIR generation", "Planned. Screens are previews.", "Buttons say the feature is coming later. No model is called."],
        ["Redis, Celery, pgvector, an external LLM", "Not installed and not required", "Nothing in the running application depends on them."],
    ],
    [W * 0.28, W * 0.32, W * 0.40],
))
add(caption("Table 1. Implementation status after inspecting the source, not the older roadmap text."))
add(h2("1.4 Who it is for"))
add(bullets([
    "Admin: manages people and their roles.",
    "Quality manager: reviews supplier performance and assigns work.",
    "Quality engineer: records issues and, through the API, can upload evidence.",
    "Supplier user: sees only the one supplier they belong to.",
    "A teacher or examiner: can install the project and follow the walkthrough in Chapter 15.",
]))
add(P(
    "There is no fixed limit on how many people may use the system at the same time. No capacity test was recorded for this manual, so no user-count or document-count limit is stated."
))

# ========== 2 ==========
add(h1("2. Application architecture"))
add(P(
    "The phone never talks to PostgreSQL directly. It sends HTTP requests to FastAPI. FastAPI checks the login token, applies the role rules, and reads or writes the database. Uploaded file bytes are stored on disk. Only the description of the file is stored in PostgreSQL."
))
add(h2("2.1 Working architecture"))
add(code(
    "Android or iOS app (Expo Go)\n"
    "        |  HTTP and JSON, Bearer token\n"
    "        v\n"
    "     FastAPI  (uvicorn, port 8000)\n"
    "        |\n"
    "        +------------------+------------------+\n"
    "        |                  |                  |\n"
    "        v                  v                  v\n"
    "   PostgreSQL        Local folder         In-process job\n"
    "   application       backend/storage      reads the file\n"
    "   data              /documents/...       with PyMuPDF,\n"
    "                                          pandas, python-docx\n"
    "                                          or PaddleOCR"
))
add(caption("Figure 1. Components that exist in the code today."))
add(P(
    "Document processing runs inside the API process after upload, using FastAPI background tasks. There is no separate worker queue. "
    "OCR models are loaded by PaddleOCR when a scanned page or image needs them. The first OCR call can download models. That download was not repeated while writing this manual."
))
add(h2("2.2 Planned architecture, not running"))
add(code(
    "Extracted text  (this part exists in PostgreSQL)\n"
    "        |\n"
    "        v\n"
    "Text chunks, embeddings, vector search   [planned]\n"
    "        |\n"
    "        v\n"
    "Draft SCAR / 8D / FAIR                   [planned]\n"
    "        |\n"
    "        v\n"
    "Quality engineer reviews and approves    [planned]"
))
add(caption("Figure 2. Future analysis path. Do not treat this as a working feature."))
add(h2("2.3 What happens when someone signs in"))
add(bullets([
    "The phone sends the email and password to POST /api/auth/login.",
    "The server checks the bcrypt password hash. A wrong email and a wrong password return the same message.",
    "A valid login returns a JWT access token and the user profile, including the role.",
    "The phone stores only the token in the device keystore (expo-secure-store). The password is not kept.",
    "Later requests send Authorization: Bearer followed by the token.",
    "Every protected request loads the user from PostgreSQL again, so a role change or a deactivated account takes effect immediately.",
    "The token expires after ACCESS_TOKEN_EXPIRE_MINUTES, which defaults to 60. There is no refresh token. Logout deletes the token on the phone only.",
]))

# ========== 3 ==========
add(h1("3. Technology stack"))
add(P(
    "Versions below were read from the project files or from this Mac on 12 October 2026. "
    "A version with a caret or tilde is the constraint in package.json, not a promise that every install resolves to one exact build."
))
add(h2("3.1 Verified tools on the machine used to prepare this manual"))
add(table(
    ["Tool", "Version observed", "Required?"],
    [
        ["Node.js", "v26.8.1", "Yes, to run Expo"],
        ["npm", "11.19.0", "Yes, to install the mobile app"],
        ["Python", "3.13.16 in backend/.venv", "Yes. The README also allows 3.11 or newer."],
        ["PostgreSQL", "17.11 (Homebrew)", "Yes. The README allows 14 or newer."],
        ["Git remote", "github.com/Athuleb/AI-Powered-SQP-DAS", "Needed only to clone"],
    ],
    [W * 0.28, W * 0.42, W * 0.30],
))
add(caption("Table 2. Versions confirmed on this computer. Another computer may differ inside the ranges in the README."))
add(h2("3.2 Mobile"))
add(table(
    ["Technology", "Constraint", "Why it is used", "Required"],
    [
        ["React Native", "0.86.3", "Draws the screens on Android and iOS.", "Yes"],
        ["React", "19.2.3", "The UI library React Native is built on.", "Yes"],
        ["JavaScript", "No TypeScript in this app", "All mobile source files are .js.", "Yes"],
        ["Expo", "~57.0.27", "Runs the app in Expo Go without a store build.", "Yes"],
        ["React Navigation", "7.x", "Login stack, tabs, and pushed screens.", "Yes"],
        ["Axios", "^1.20.0", "Calls the REST API.", "Yes"],
        ["expo-secure-store", "~57.0.4", "Stores the login token in the keystore.", "Yes"],
    ],
    [W * 0.24, W * 0.18, W * 0.40, W * 0.18],
))
add(caption("Table 3. Main mobile technologies. Chapter 4 lists every direct package."))
add(h2("3.3 Backend and data"))
add(table(
    ["Technology", "Constraint", "Why it is used", "Required"],
    [
        ["FastAPI", ">=0.115", "HTTP API and Swagger UI.", "Yes"],
        ["Uvicorn", ">=0.30", "Runs the API.", "Yes"],
        ["Pydantic", ">=2.8", "Checks request and response data.", "Yes"],
        ["SQLAlchemy", ">=2.0", "Talks to PostgreSQL from Python.", "Yes"],
        ["Alembic", ">=1.13", "Creates and updates tables.", "Yes"],
        ["psycopg", ">=3.2", "PostgreSQL driver.", "Yes"],
        ["PostgreSQL", "14+", "Stores users, suppliers, issues and document metadata.", "Yes"],
        ["Local disk", "STORAGE_PROVIDER=local", "Stores uploaded file bytes.", "Yes, for the current storage setting"],
    ],
    [W * 0.22, W * 0.20, W * 0.38, W * 0.20],
))
add(caption("Table 4. Backend and database technologies."))
add(P(
    "PyJWT and bcrypt handle tokens and passwords. PyMuPDF, pandas, openpyxl, xlrd, python-docx and Pillow read uploaded files. "
    "PaddlePaddle and PaddleOCR are listed only for Python earlier than 3.14. On Python 3.14 those two lines are skipped and the health check can report OCR as unavailable. This manual was prepared with Python 3.13.16, so those packages are eligible to install."
))
add(note(
    "spaCy, Transformers, PyTorch as a direct dependency, pgvector, Redis and Celery are not in requirements.txt. They are not installed dependencies. They belong only to the future design in Chapter 11.",
    "info",
))

# ========== 4 ==========
add(h1("4. Installed packages explained"))
add(P(
    "This chapter lists direct dependencies only. npm also installs many packages that those dependencies need. That longer list is in mobile/package-lock.json and is not repeated here, because those packages are not chosen one by one by this project."
))
add(h2("4.1 Mobile runtime packages"))
add(table(
    ["Package", "Constraint", "Purpose"],
    [
        ["expo", "~57.0.27", "Expo SDK. npm start opens the development server."],
        ["react", "19.2.3", "UI components and hooks."],
        ["react-native", "0.86.3", "Native mobile rendering."],
        ["@react-navigation/native", "^7.5.0", "Navigation container in AppNavigator."],
        ["@react-navigation/native-stack", "^7.20.0", "Login, registration, and pushed screens."],
        ["@react-navigation/bottom-tabs", "^7.20.0", "Home, Issues, Suppliers, Documents, Profile."],
        ["react-native-screens", "~4.26.0", "Native screen containers used by React Navigation."],
        ["react-native-safe-area-context", "~5.7.0", "Keeps content clear of the notch and home indicator."],
        ["axios", "^1.20.0", "HTTP client in mobile/src/services/api.js."],
        ["expo-secure-store", "~57.0.4", "Token storage in tokenStorage.js. Also an Expo plugin in app.json."],
        ["expo-constants", "~57.0.21", "Reads the Expo host so the API URL can be detected."],
        ["expo-status-bar", "~57.0.1", "Status bar style in App.js."],
        ["@expo/vector-icons", "^15.0.2", "Material Community Icons on buttons and tabs."],
        ["expo-document-picker", "~57.0.3", "Installed for choosing a file. The upload button does not call it yet."],
        ["expo-image-picker", "~57.0.20", "Installed for camera or gallery. No working upload screen calls it yet."],
        ["expo-file-system", "~57.0.7", "Installed for reading local files. Not wired to the document API yet."],
        ["expo-sharing", "~57.0.22", "Installed for sharing a file from the phone. Not wired to download yet."],
    ],
    [W * 0.38, W * 0.18, W * 0.44],
))
add(caption("Table 5. Direct dependencies in mobile/package.json."))
add(h2("4.2 Mobile development packages"))
add(table(
    ["Package", "Constraint", "Purpose"],
    [
        ["eslint", "^9.39.5", "Checks JavaScript style. npm run lint."],
        ["eslint-config-expo", "^57.0.2", "Expo's recommended ESLint rules."],
        ["eslint-config-prettier", "^10.1.8", "Stops ESLint arguing with Prettier."],
        ["prettier", "^3.9.9", "Formats code. npm run format and npm run format:check."],
    ],
    [W * 0.34, W * 0.20, W * 0.46],
))
add(caption("Table 6. Development dependencies. They are not inside the running app."))
add(h2("4.3 Python runtime packages"))
add(table(
    ["Package", "Constraint", "Purpose"],
    [
        ["fastapi", ">=0.115", "API routes, dependency injection, OpenAPI."],
        ["uvicorn[standard]", ">=0.30", "ASGI server. The [standard] extra adds the reload watcher."],
        ["python-multipart", ">=0.0.9", "File uploads and the Swagger login form."],
        ["pydantic", ">=2.8", "Schemas in backend/app/schemas."],
        ["pydantic-settings", ">=2.4", "Loads backend/.env into Settings."],
        ["email-validator", ">=2.1", "Checks email addresses."],
        ["sqlalchemy", ">=2.0", "ORM models and queries."],
        ["psycopg[binary]", ">=3.2", "PostgreSQL driver. A postgresql:// URL is rewritten to the psycopg driver."],
        ["alembic", ">=1.13", "Migrations in backend/alembic/versions."],
        ["PyJWT", ">=2.8", "Creates and checks JWT access tokens."],
        ["bcrypt", ">=4.1", "Hashes passwords. The hash is stored, never the password."],
        ["PyMuPDF", ">=1.24", "Reads PDF text and renders a page for OCR."],
        ["pandas", ">=2.2", "Reads Excel and CSV tables."],
        ["openpyxl", ">=3.1", "Engine pandas uses for .xlsx."],
        ["xlrd", ">=2.0.1", "Reads legacy .xls cell values. It does not run macros."],
        ["python-docx", ">=1.1", "Reads .docx paragraphs and tables."],
        ["Pillow", ">=10.3", "Checks images and reads width and height."],
        ["paddlepaddle", ">=3.2,<4 and Python &lt; 3.14", "Runtime for PaddleOCR. Skipped on Python 3.14."],
        ["paddleocr", ">=3.0 and Python &lt; 3.14", "OCR engine. Skipped on Python 3.14."],
    ],
    [W * 0.28, W * 0.30, W * 0.42],
))
add(caption("Table 7. Every package named in backend/requirements.txt."))
add(h2("4.4 Python test packages"))
add(table(
    ["Package", "Constraint", "Purpose"],
    [
        ["requirements.txt", "included by -r", "Tests install the runtime packages as well."],
        ["pytest", ">=8.0", "Runs backend/tests."],
        ["httpx", ">=0.27", "Used by FastAPI TestClient."],
        ["xlwt", ">=1.3", "Builds old .xls files for tests only."],
    ],
    [W * 0.28, W * 0.22, W * 0.50],
))
add(caption("Table 8. backend/requirements-dev.txt. Install this only when you want to run tests."))

# ========== 5 ==========
add(h1("5. Folder structure and source code guide"))
add(code(
    "AI-Powered-SQP-DAS/\n"
    "  mobile/          Expo application\n"
    "  backend/         FastAPI application, tests, migrations\n"
    "  database/        setup.sh creates the empty database only\n"
    "  docs/            Architecture, API notes, this generator\n"
    "  README.md        Short start guide. Some status lines are older than the code.\n"
    "  .env.example     Overview of variables. Not read by the apps.\n"
    "  .gitignore       Ignores .env, virtualenv and storage files"
))
add(caption("Figure 3. Top of the repository."))
add(h2("5.1 Mobile"))
add(table(
    ["Path", "What it does"],
    [
        ["mobile/App.js", "Wraps the app in the auth provider and the navigator."],
        ["mobile/index.js", "Expo entry file."],
        ["mobile/app.json", "App name, version 0.3.0, icons, bundle ids."],
        ["mobile/src/navigation/AppNavigator.js", "Splash, then Login, or the main app if a token is valid."],
        ["mobile/src/navigation/AuthNavigator.js", "Login and Registration."],
        ["mobile/src/navigation/TabNavigator.js", "The five bottom tabs."],
        ["mobile/src/navigation/MainNavigator.js", "Pushes details, forms, and the preview screens."],
        ["mobile/src/context/AuthContext.js", "Holds the signed-in user and restores the session."],
        ["mobile/src/services/api.js", "Axios client, error messages, endpoint paths."],
        ["mobile/src/services/authService.js", "Login, registration, logout, session restore."],
        ["mobile/src/services/dataService.js", "Real calls for users, suppliers, issues and dashboard. Documents and notifications are still sample data."],
        ["mobile/src/services/tokenStorage.js", "SecureStore, with a memory fallback where SecureStore is missing."],
        ["mobile/src/utils/permissions.js", "Hides buttons. The server still enforces the rule."],
        ["mobile/src/constants/config.js", "Chooses the API host and port."],
        ["mobile/src/screens/", "One folder per screen."],
        ["mobile/src/components/", "Shared buttons, inputs, cards and the login frame."],
        ["mobile/src/assets/", "App icons referenced by app.json."],
    ],
    [W * 0.46, W * 0.54],
))
add(caption("Table 9. Important mobile files that exist."))
add(h2("5.2 Backend"))
add(table(
    ["Path", "What it does"],
    [
        ["backend/app/main.py", "Creates the FastAPI app, CORS, upload size check, and startup."],
        ["backend/app/api/router.py", "Mounts every route group under /api."],
        ["backend/app/api/routes/", "auth, users, suppliers, quality issues, dashboard, documents, health."],
        ["backend/app/api/deps.py", "Reads the token and requires a role."],
        ["backend/app/core/config.py", "Settings from the environment."],
        ["backend/app/core/security.py", "Password rules, bcrypt, JWT."],
        ["backend/app/core/permissions.py", "Who may see or edit a supplier, issue, or document."],
        ["backend/app/models/", "SQLAlchemy tables."],
        ["backend/app/schemas/", "JSON shapes. Responses use camelCase."],
        ["backend/app/services/", "Business rules, including document processors."],
        ["backend/app/seed.py", "Command python -m app.seed."],
        ["backend/app/reset_demo_users.py", "Deletes the seven old demo emails only."],
        ["backend/app/bootstrap_admin.py", "Creates the first administrator."],
        ["backend/alembic/versions/", "0001 users and issues, 0002 documents, 0003 nullable user links."],
        ["backend/tests/", "pytest suite against a separate database whose name ends in _test."],
        ["backend/storage/", "Local uploaded files. This folder is not part of Git."],
        ["backend/samples/", "Sample files used by tests and tools, including a corrupted PDF."],
    ],
    [W * 0.42, W * 0.58],
))
add(caption("Table 10. Important backend paths."))
add(P("database/setup.sh only creates the empty database supplier_quality_ai. It does not create tables. Alembic does that."))

# ========== 6 ==========
add(h1("6. Mobile application screens"))
add(P(
    "When the app opens it shows a short splash while it looks for a saved token. If the token is missing or rejected, the Login screen is shown. Registration is one tap away. After a successful login the five tabs appear."
))
add(table(
    ["Screen", "Purpose", "Actions", "API", "Status"],
    [
        ["Splash", "Wait while the saved token is checked.", "None", "GET /api/auth/me", "Implemented"],
        ["Login", "Title SQP-DAS and the full subtitle. Email and password.", "Sign in, show or hide password, open registration", "POST /api/auth/login", "Implemented. Layout not clicked on a phone for this manual."],
        ["Registration", "Name, email, passwords, role, supplier, prototype code.", "Create account, return to Login", "GET /api/auth/registration-options and POST /api/auth/register", "Implemented. Not clicked on a phone for this manual."],
        ["Dashboard", "Counts and recent issues.", "Open an issue or a module", "GET /api/dashboard", "Implemented against the API"],
        ["Quality issues", "Searchable issue list", "Open, create, filter", "GET and POST /api/quality-issues", "Implemented against the API"],
        ["Issue details", "One issue, status, linked files", "Edit, assign, change status where allowed", "GET /api/quality-issues/{id}", "Issue data is real. AI and report buttons are previews."],
        ["Issue form", "Create or edit an issue", "Save", "POST or PUT /api/quality-issues", "Implemented for roles that may edit"],
        ["Suppliers", "Supplier list", "Search, open, create if allowed", "GET and POST /api/suppliers", "Implemented against the API"],
        ["Supplier details", "One supplier and counts", "Edit status if allowed", "GET /api/suppliers/{id}", "Implemented. Linked documents on this screen come from sample data."],
        ["Supplier form", "Create or edit", "Save", "POST or PUT /api/suppliers", "Implemented for manager and admin"],
        ["Documents", "List of document cards", "Filter. Upload shows a coming-later message.", "None. getDocuments reads mockData.js", "Partial. The list is not the database."],
        ["Users", "Admin user list", "Create, edit, activate", " /api/users", "Implemented for admin"],
        ["User form", "Admin creates any role, including admin", "Save", "POST or PUT /api/users", "Implemented for admin"],
        ["Profile", "Name, role, company", "Log out, open settings", "User already loaded", "Implemented"],
        ["Settings", "App information and logout", "Some rows are placeholders", "None for the placeholders", "Partial"],
        ["Notifications", "Sample notices", "Mark read in memory only", "None", "Planned. Sample data only."],
        ["AI Analysis", "Explains a future analysis screen", "Button says coming later", "None", "Planned"],
        ["Reports, SCAR, 8D, FAIR", "Layout previews", "Do not generate a file", "None", "Planned"],
        ["Corrective action", "Layout preview", "Save is not stored", "None", "Planned"],
    ],
    [W * 0.16, W * 0.24, W * 0.24, W * 0.18, W * 0.18],
))
add(caption("Table 11. Screens found under mobile/src/screens and wired in the navigators."))

# ========== 7 ==========
add(h1("7. User types, accounts and permissions"))
add(P(
    "The code defines exactly four roles. Their stored values are ADMIN, QUALITY_MANAGER, QUALITY_ENGINEER and SUPPLIER_USER. "
    "There is no fifth role. The number of real people is not fixed: it is however many accounts exist in PostgreSQL. "
    "No concurrent-user limit was found in the code."
))
add(table(
    ["Role", "Purpose", "What the server allows"],
    [
        ["Admin", "Run the system", "Manage users and roles, manage suppliers, see issues and documents, delete a document. Cannot deactivate or re-role their own account."],
        ["Quality manager", "Lead the quality team", "Manage suppliers, see all issues, change status, assign an engineer, review documents. Cannot open user administration or become an admin by editing a request."],
        ["Quality engineer", "Record and follow issues", "See suppliers and issues, create issues, edit issues assigned to them, upload documents through the API. Cannot administer users."],
        ["Supplier user", "One supplier's contact", "Must be linked to one active supplier. Sees only that supplier's issues and documents. A different id returns 404, not the other supplier's data."],
    ],
    [W * 0.18, W * 0.24, W * 0.58],
))
add(caption("Table 12. Rules enforced in backend/app/core/permissions.py and the route dependencies."))
add(h2("7.1 How many demo accounts the seed command creates"))
add(P(
    "python -m app.seed creates zero user accounts. The function seed_demo_data returns a user count of 0. "
    "It inserts up to eight sample suppliers if their codes are missing. It inserts thirteen sample quality issues only when two things are true: the issues table is empty, and at least one internal user already exists to record as the creator. "
    "It refuses to run when ENVIRONMENT is production. The old --reset flag no longer deletes rows."
))
add(P(
    "The file backend/app/services/seed.py still lists seven former development emails. They are the deletion list for python -m app.reset_demo_users --confirm. They are not created by the seed command."
))
add(table(
    ["Former email", "Former role", "Created by seed now?"],
    [
        ["admin@orionauto.example", "Admin", "No"],
        ["manager@orionauto.example", "Quality manager", "No"],
        ["priya.nair@orionauto.example", "Quality engineer", "No"],
        ["rahul.menon@orionauto.example", "Quality engineer", "No"],
        ["anita.thomas@orionauto.example", "Quality engineer", "No"],
        ["suresh.varma@abcmfg.example", "Supplier user for SUP-001", "No"],
        ["karthik.rajan@southernforge.example", "Supplier user for SUP-003", "No"],
    ],
    [W * 0.46, W * 0.32, W * 0.22],
))
add(caption("Table 13. Seven emails kept only so the reset command can remove them. Four of them are a subset, not the full list."))
add(note(
    "SEED_USER_PASSWORD still defaults to ChangeMe@123 in the example environment file, but the seed command does not use it to create logins. "
    "On the development database used while preparing this manual, those seven accounts were deleted and a login attempt returned 401. "
    "Do not expect ChangeMe@123 to sign in.",
    "warn",
))
add(h2("7.2 How to get an account"))
add(bullets([
    "On the phone, choose Create an account. Quality Engineer does not need a supplier. Supplier User must pick an active supplier. The prototype verification code defaults to 34567.",
    "Quality Manager appears in the public form only if ALLOW_PUBLIC_MANAGER_REGISTRATION is true. The default is false.",
    "Admin cannot be chosen on the public form. An existing admin can create one from the Users screen, or you create the first admin with python -m app.bootstrap_admin.",
    "That command needs INITIAL_ADMIN_SECRET in backend/.env. It refuses to run in production and refuses to run if any admin already exists.",
    "Passwords must be at least 8 characters, at most 72 bytes, and contain a letter and a number. They are stored as bcrypt hashes.",
]))

# ========== 8 ==========
add(h1("8. Database design"))
add(P(
    "PostgreSQL database name used by database/setup.sh is supplier_quality_ai. Tables are created by Alembic, not by the setup script. "
    "The connection string is DATABASE_URL. A value that starts with postgresql:// is changed in code to use the psycopg driver. Never put the real password in a document or in Git."
))
add(h2("8.1 Tables"))
add(table(
    ["Table", "Purpose", "Important links"],
    [
        ["users", "People who can sign in. Email is unique and stored in lower case. password_hash is never sent to the phone.", "supplier_id points at suppliers for a supplier user. Nullable."],
        ["suppliers", "Companies that provide parts. supplier_code is unique. status is ACTIVE, INACTIVE or SUSPENDED.", "quality_issues.supplier_id and documents.supplier_id point here."],
        ["quality_issues", "One defect record: part, description, severity, status, dates and quantities. issue_number is unique.", "supplier_id is required. created_by_id, assigned_engineer_id and updated_by_id point at users and may be empty."],
        ["documents", "Metadata of one uploaded file: names, type, size, checksum, storage key, category, status, processing status.", "supplier_id and quality_issue_id are optional. uploaded_by_id points at users and may be empty. The bytes are not in this table."],
        ["document_extractions", "Text and structured JSON taken from one document, plus page or sheet counts and whether OCR was used.", "document_id is unique and is deleted with the document row."],
    ],
    [W * 0.24, W * 0.40, W * 0.36],
))
add(caption("Table 14. Tables defined by the SQLAlchemy models and migrations 0001, 0002 and 0003."))
add(code(
    "suppliers\n"
    "  |-- many quality issues\n"
    "  |     created by, assigned to, and updated by a user (those links may be empty)\n"
    "  |\n"
    "  |-- many documents\n"
    "        uploaded by a user (that link may be empty)\n"
    "        |-- one extraction result"
))
add(caption("Figure 4. Relationships. A user link on an issue or document can be empty after a demo account is removed."))
add(P(
    "Primary keys are integers. Two sequences, issue_number_seq and document_number_seq, allocate QIR and DOC numbers so two requests do not get the same number. "
    "Migration 0003 made created_by_id and uploaded_by_id nullable and set the user foreign keys to ON DELETE SET NULL. That lets a development reset remove a user without deleting the issue or the file."
))
add(h2("8.2 Keeping data safe"))
add(bullets([
    "Run alembic upgrade head to create or update tables. It applies only migrations that are not yet applied.",
    "Do not run alembic downgrade on a database you need to keep unless you have a backup. Downgrade of 0003 fails if a user link is already empty.",
    "python -m app.seed does not wipe tables. Running it again skips supplier codes and issues that already exist.",
    "python -m app.reset_demo_users --confirm deletes only the seven emails in Table 13. It keeps suppliers, issues and documents.",
    "Tests use a different database whose name ends with _test. They do not empty the development database.",
]))

# ========== 9 ==========
add(h1("9. Documents handled by the application"))
add(P(
    "The server accepts eight extensions, grouped into five file families. The extension, the declared type, and the first bytes of the file must agree. A renamed program is rejected. "
    "The phone's Upload Document button does not send a file. Upload works through the API."
))
add(h2("9.1 Counts"))
add(bullets([
    "File extensions accepted: 8 (.pdf, .xlsx, .xls, .docx, .jpg, .jpeg, .png, .csv).",
    "File families: 5 (PDF, Excel, Word, image, CSV).",
    "Document categories: 15 labels, listed below. A category is not the same thing as a file format.",
    "Default size limit: 25 megabytes, from MAX_UPLOAD_SIZE_MB. This is a size limit, not a count of files.",
    "No fixed maximum number of documents was found. Storage grows until the disk or the database is full. No capacity number was measured.",
    "PDF text extraction stops after EXTRACT_MAX_PDF_PAGES, default 500. OCR of one PDF stops after OCR_MAX_PDF_PAGES, default 25.",
    "Extracted text is capped at 2,000,000 characters. Excel and CSV reading stops after 5,000 rows per sheet.",
]))
add(h2("9.2 Categories"))
add(P(
    "QUALITY_REPORT, INSPECTION_REPORT, SUPPLIER_REPORT, DRAWING, SPECIFICATION, TEST_REPORT, COA, CERTIFICATE, NCR, CUSTOMER_COMPLAINT, CORRECTIVE_ACTION, AUDIT_REPORT, PHOTOS and OTHER. "
    "GET /api/documents/options returns this list so a client does not have to hard-code it. The mobile list does not call that endpoint yet."
))
add(h2("9.3 PDF"))
add(P(
    "A PDF is a page-based report. A supplier might send an inspection report or a drawing print. PyMuPDF opens the file, counts the pages, and reads text page by page. Password-protected and empty PDFs fail with a safe message. "
    "A page with fewer than OCR_MIN_CHARS_PER_PAGE non-space characters, default 25, is treated as scanned. That page is rendered to an image and passed to PaddleOCR. The result keeps page references in structured_data. If OCR is disabled or not installed, a scanned page is recorded as skipped rather than crashing the API at startup."
))
add(h2("9.4 Excel"))
add(P(
    "An Excel file is a workbook of sheets, rows and columns. pandas reads .xlsx with openpyxl and legacy .xls with xlrd. Headers and cell values become tables in the extraction JSON. Formulas are not executed. Macros are not run. xlsm and other macro extensions are in the rejected list."
))
add(h2("9.5 Word"))
add(P(
    "A .docx file is a Word document. python-docx reads paragraphs and tables. It does not run embedded macros. docm is rejected."
))
add(h2("9.6 Images and OCR"))
add(P(
    "JPEG and PNG files are photographs or scans. Pillow checks that the file is a real image and records its size. PaddleOCR then reads any text in the picture. "
    "OCR means Optical Character Recognition: the computer looks at pixels and proposes letters. It can miss faint print or confuse a character. The average confidence of the recognised lines is stored when the engine provides it. An image with no readable text can finish with empty text and still be a valid stored document."
))
add(h2("9.7 CSV"))
add(P(
    "A CSV file is a text table. pandas reads it into rows and columns. The server accepts several common CSV content types because phones often label them poorly. The content is still checked so that a program file cannot slip through."
))
add(h2("9.8 Lifecycle on the server"))
add(code(
    "Client sends the file to POST /api/documents/upload\n"
    "        |\n"
    "        v\n"
    "Validate extension, declared type, and file signature\n"
    "        |\n"
    "        v\n"
    "Store bytes under backend/storage/documents/year/month/\n"
    "        |\n"
    "        v\n"
    "Insert a documents row (status PENDING)\n"
    "        |\n"
    "        v\n"
    "Background job extracts text or runs OCR\n"
    "        |\n"
    "        v\n"
    "Insert or update document_extractions\n"
    "        |\n"
    "        v\n"
    "processing_status becomes COMPLETED or FAILED"
))
add(caption("Figure 5. Server document path. The phone app does not perform this path yet."))
add(P(
    "A failed extraction stores a short message that is safe to show. It does not return a file path or a stack trace to the client. An admin can soft-delete a document. The row and the file are kept. Archive hides a document from the default list."
))

# ========== 10 ==========
add(h1("10. Quality documents and reports"))
add(P(
    "An input document is evidence the supplier or the engineer already has: an inspection report, a certificate, a complaint, or a photograph. "
    "A generated report is a new document the system would write, such as a SCAR. Input upload exists on the server. Generated reports are not produced by the code."
))
add(table(
    ["Report", "Meaning", "Typical contents", "In this project"],
    [
        ["SCAR", "Supplier Corrective Action Request", "What failed, containment, root cause, corrective and preventive action, and a due date.", "Screen is a layout preview. Generation is planned."],
        ["8D", "Eight Disciplines report", "A structured problem-solving record. See the list below.", "Screen is a layout preview. Generation is planned."],
        ["FAIR", "First Article Inspection Report", "Proof that the first parts match the drawing: dimensions, results, and approvals.", "Screen is a layout preview. Generation is planned."],
        ["Corrective action", "The action taken so the defect does not return", "Action, owner, date, and evidence that it worked.", "Screen is a layout preview. Saving is not stored."],
    ],
    [W * 0.16, W * 0.22, W * 0.32, W * 0.30],
))
add(caption("Table 15. Report types. None of them is generated or approved by the software today."))
add(h2("10.1 The eight disciplines"))
add(P("The project screens use the name 8D. The usual teaching model also has a preparation step called D0. The eight disciplines are D1 to D8."))
add(bullets([
    "D0, preparation: notice the problem and decide that an 8D is needed. This step sits before the eight disciplines.",
    "D1: form the team.",
    "D2: describe the problem.",
    "D3: contain the problem so more bad parts do not ship.",
    "D4: find and verify the root cause.",
    "D5: choose corrective actions.",
    "D6: put those actions in place.",
    "D7: stop the problem returning.",
    "D8: recognise the team and close the report.",
]))
add(note("Even when generation is built, a draft is not an approved report until a quality engineer reviews it. The current screens do not store that review.", "info"))

# ========== 11 ==========
add(h1("11. AI and intelligent document analysis"))
add(P(
    "No AI model is called by this repository. There is no LLM client, no embedding table, no pgvector extension, and no RAG pipeline. "
    "The AI Analysis screen tells the user the feature is later work. Issue-detail buttons for AI, SCAR, 8D and FAIR do the same."
))
add(P("The words below are the ideas the later phases are expected to use. They are not working features."))
add(bullets([
    "NLP, natural language processing: software that works with human language, such as the text extracted from a report.",
    "Machine learning: a model that learned patterns from examples. None is trained or loaded for analysis here.",
    "Embedding: a list of numbers that represents a piece of text so similar pieces can be found. Not implemented.",
    "Vector search and pgvector: a database search over those number lists. Not implemented. PostgreSQL is used only for ordinary tables.",
    "RAG, retrieval-augmented generation: find the relevant extracted pages first, then ask a language model to draft from those pages only.",
    "LLM, large language model: a text model that can draft a paragraph. No provider key and no provider call exist in the code.",
    "Evidence traceability: every statement in a draft should point at a page or a row that was actually extracted.",
    "Hallucination: the model writes a measurement or a cause that was not in the file. The design must reject that.",
    "Human in the loop: the engineer accepts, edits, or rejects the draft. That approval flow is planned, not built.",
]))
add(code(
    "Extracted documents     [server stores this]\n"
    "        |\n"
    "        v\n"
    "Text chunks             [planned]\n"
    "        |\n"
    "        v\n"
    "Embeddings and retrieval [planned]\n"
    "        |\n"
    "        v\n"
    "AI draft of SCAR / 8D / FAIR [planned]\n"
    "        |\n"
    "        v\n"
    "Quality engineer review [planned]"
))
add(caption("Figure 6. Planned analysis. Only the extracted-document box exists."))
add(P(
    "The extraction row is commented in the model as input for a future phase. That is why the text is saved in a structured form with page and sheet information. Saving the text is not the same as analysing it."
))

# ========== 12 ==========
add(h1("12. Prerequisites and system requirements"))
add(P(
    "This manual was prepared on a Mac with Apple Silicon. The versions in Table 2 were observed here. "
    "The README allows a wider range: Node.js 20 or newer, Python 3.11 or newer, and PostgreSQL 14 or newer."
))
add(h2("12.1 Software you need"))
add(bullets([
    "Git, to clone the repository.",
    "Node.js and npm, to install and start the mobile app.",
    "Python 3 and pip, to run the API. On this Mac the virtual environment uses Python 3.13.16.",
    "PostgreSQL, including the psql and createdb commands.",
    "Expo Go on a phone, or an emulator, to open the mobile app.",
]))
add(h2("12.2 Optional software"))
add(bullets([
    "Android Studio and an Android emulator, if you do not use a phone. Expo Go is enough for normal testing.",
    "Xcode and the iOS Simulator, only if you want the iOS simulator. They are not required for Expo Go.",
    "A second terminal window. You need one for the API and one for Expo.",
]))
add(h2("12.3 Not required"))
add(P(
    "Docker is not used by the setup script. Redis and Celery are not installed. A JDK is not required. "
    "No external AI account or API key is read by the application. S3 settings exist in the example environment file but are unused while STORAGE_PROVIDER is local."
))

# ========== 13 ==========
add(h1("13. Complete installation guide"))
add(P("Run the commands in order the first time. Later, use Chapter 14 and skip the install steps. Commands were checked against the repository. They were not all re-run on Windows or Linux while writing this manual."))
add(h2("13.1 Clone the project"))
add(P("macOS, Linux, or Git Bash. This downloads the code and moves into the folder."))
add(code("git clone https://github.com/Athuleb/AI-Powered-SQP-DAS.git\ncd AI-Powered-SQP-DAS"))
add(P("If you already have the folder, skip clone and cd into it."))
add(h2("13.2 Install and start PostgreSQL"))
add(P("On this Mac, Homebrew installs PostgreSQL 17 and brew services keeps it running."))
add(code("brew install postgresql@17\nbrew services start postgresql@17\npsql --version"))
add(P(
    "If the shell cannot find psql, Homebrew's bin directory is not on your PATH. On Apple Silicon that directory is often /opt/homebrew/opt/postgresql@17/bin. Add it to your shell profile, then open a new terminal. The exact path was not re-checked for every Mac."
))
add(P("Windows and Linux installers differ. Install PostgreSQL 14 or newer, start the service, and confirm that psql can connect. The rest of the backend commands are the same once Python and the database exist."))
add(h2("13.3 Create the empty database"))
add(P("From the repository root. The script creates supplier_quality_ai if it is missing. It does not create tables. It is safe to run again."))
add(code("./database/setup.sh"))
add(P("Connection uses PGHOST, PGPORT, PGUSER and PGPASSWORD when you set them. The defaults are localhost, port 5432, and your operating-system user."))
add(h2("13.4 Backend virtual environment"))
add(P(
    "A virtual environment is a private folder of Python packages for this project. It stops this project's libraries from changing the Python used by other work. You must turn it on in each new terminal before you run the API, Alembic, or the seed command."
))
add(P("macOS or Linux, from the repository root:"))
add(code("cd backend\npython3 -m venv .venv\nsource .venv/bin/activate"))
add(P("On the machine used for this manual, the existing environment was created with Python 3.13. If python3 is older than 3.11, install Python 3.13 and create the environment with that interpreter instead."))
add(P("Windows PowerShell, from the repository root. This Windows form was not executed here:"))
add(code("cd backend\npy -3.13 -m venv .venv\n.venv\\Scripts\\Activate.ps1"))
add(h2("13.5 Install Python packages"))
add(P("The prompt must show (.venv). You are inside the backend folder."))
add(code("pip install -r requirements.txt"))
add(P("Install the test packages only when you want pytest:"))
add(code("pip install -r requirements-dev.txt"))
add(P("The first time OCR is used, PaddleOCR may download model files. That is separate from pip install. If you are on Python 3.14, the OCR packages are skipped and the API can still start."))
add(h2("13.6 Configure the backend"))
add(P("macOS or Linux, inside backend:"))
add(code("cp .env.example .env"))
add(P("Windows PowerShell, inside backend. Not executed here:"))
add(code("Copy-Item .env.example .env"))
add(P("Open backend/.env in an editor. Set DATABASE_URL to your PostgreSQL user. Example shapes, with placeholders:"))
add(code("postgresql://your_os_user@localhost:5432/supplier_quality_ai\npostgresql://username:password@localhost:5432/supplier_quality_ai"))
add(P("Generate a JWT signing key and paste it as SECRET_KEY. Do not use the placeholder that starts with replace_with. The API refuses to start if the key is missing, shorter than 32 characters, or still the placeholder."))
add(code("python -c \"import secrets; print(secrets.token_hex(32))\""))
add(P("The same command works as openssl rand -hex 32 when OpenSSL is installed. Put the printed line in .env and do not share it."))
add(P("Chapter Appendix B explains every variable. For a first run, also set INITIAL_ADMIN_SECRET to a long random string if you want to create the first admin from the terminal."))
add(h2("13.7 Create the tables"))
add(P("Inside backend, with the virtual environment on:"))
add(code("alembic upgrade head"))
add(note("This changes the database structure. Do not downgrade a database that holds work you need.", "warn"))
add(h2("13.8 Load sample suppliers"))
add(code("python -m app.seed"))
add(P(
    "This does not create logins. If you have not created an admin or an engineer yet, it adds suppliers and skips the thirteen issues, then tells you to create an administrator and run the command again. "
    "After an internal user exists, run it once more to add the issues. A second successful run does not duplicate existing supplier codes or existing issues."
))
add(h2("13.9 Start the API"))
add(P("Inside backend, with the virtual environment on. Leave this terminal open."))
add(code("uvicorn app.main:app --reload --host 0.0.0.0"))
add(bullets([
    "app.main:app means the app object in app/main.py.",
    "--reload restarts the server when you edit code. Use it only on your own computer.",
    "--host 0.0.0.0 lets a phone on the same network reach the computer. localhost alone is not enough for a physical phone.",
]))
add(P("Check these addresses in a browser on the same computer:"))
add(bullets([
    "http://localhost:8000/api/health should mention the database.",
    "http://localhost:8000/docs is Swagger, where you can try the API.",
    "The API prefix is /api. The server root is port 8000.",
]))
add(h2("13.10 Install the mobile app"))
add(P("Open a second terminal. Do not stop the API."))
add(code("cd mobile\nnpm install"))
add(P("npm install reads package.json and package-lock.json and downloads the JavaScript packages into node_modules."))
add(h2("13.11 Tell the phone where the API is"))
add(code("cp .env.example .env"))
add(P(
    "mobile/.env.example leaves EXPO_PUBLIC_API_URL empty. Empty means the app uses the computer that is serving the Expo bundle, on EXPO_PUBLIC_API_PORT, which defaults to 8000. "
    "That is the right choice for Expo Go on a phone that is on the same Wi-Fi. You do not have to type an IP address in the normal case."
))
add(P("Set EXPO_PUBLIC_API_URL only when auto-detect is wrong:"))
add(bullets([
    "Android emulator: http://10.0.2.2:8000. The code uses this when the detected host is localhost on Android.",
    "iOS Simulator on the same Mac: http://localhost:8000.",
    "A physical phone, if you set the URL yourself: http://YOUR-COMPUTER-IP:8000. Replace YOUR-COMPUTER-IP with the computer's Wi-Fi address. Do not use localhost on the phone. localhost would mean the phone itself.",
]))
add(h2("13.12 Start Expo"))
add(P("Inside the mobile folder:"))
add(code("npm start"))
add(P("A QR code appears. In Expo Go, scan it. The phone and the computer should be on the same Wi-Fi, and the API terminal must still be running with --host 0.0.0.0."))
add(P("After you change mobile/.env, stop Expo and start it again so the new value is bundled:"))
add(code("npm start -- --clear"))
add(P("package.json also provides npm run android, npm run ios, npm run lint, npm run lint:fix, npm run format and npm run format:check. android and ios need the extra emulator tools."))

# ========== 14 ==========
add(h1("14. Start the complete application"))
add(h2("14.1 First time"))
add(bullets([
    "Install Git, Node.js, Python and PostgreSQL.",
    "Start PostgreSQL.",
    "From the repository root, run ./database/setup.sh.",
    "In backend, create and activate .venv, then pip install -r requirements.txt.",
    "Copy backend/.env.example to backend/.env and set DATABASE_URL and SECRET_KEY.",
    "Run alembic upgrade head.",
    "Create the first admin, or register an engineer from the phone after the API is up. Then run python -m app.seed if you want the thirteen sample issues.",
    "In a second terminal, cd mobile, run npm install, and copy mobile/.env.example to mobile/.env if you want to override the API address.",
]))
add(h2("14.2 Every later day"))
add(P("Do not run the seed command every time. Do not create the database again."))
add(P("Terminal 1, API. The path below is this computer. On your computer, cd to your own copy of the backend folder."))
add(code(
    "cd /Users/binil/Athul/AI-Powered-SQP-DAS/backend\n"
    "source .venv/bin/activate\n"
    "uvicorn app.main:app --reload --host 0.0.0.0"
))
add(P("Windows PowerShell, in your backend folder. Not executed here:"))
add(code(".venv\\Scripts\\Activate.ps1\nuvicorn app.main:app --reload --host 0.0.0.0"))
add(P("Terminal 2, phone app:"))
add(code(
    "cd /Users/binil/Athul/AI-Powered-SQP-DAS/mobile\n"
    "npm start"
))
add(P("Before you open the phone, visit http://localhost:8000/api/health on the computer. If that page does not load, the phone cannot succeed either."))

# ========== 15 ==========
add(h1("15. Accounts and a first walkthrough"))
add(P(
    "There is no shared demo password that signs in after a fresh seed. Create an account, then use it. "
    "The development default for the prototype verification code, from backend/.env.example, is 34567. The phone does not display the expected code. The server checks it."
))
add(h2("15.1 Create the first admin from the terminal"))
add(P("Do this once, inside backend, with the virtual environment on, before any admin exists. Replace the secret with the value you put in INITIAL_ADMIN_SECRET. Replace the email and password with your own."))
add(code(
    "python -m app.bootstrap_admin \\\n"
    "  --email you@college.example \\\n"
    "  --full-name \"Your Name\" \\\n"
    "  --password \"LettersAndNumbers1\" \\\n"
    "  --secret \"the INITIAL_ADMIN_SECRET value\""
))
add(h2("15.2 Walkthrough for an evaluator"))
add(bullets([
    "Start PostgreSQL, Terminal 1 (the API), and Terminal 2 (Expo), as in Chapter 14.",
    "Open the app in Expo Go. You should see SQP-DAS and the subtitle Supplier Quality Response and Document Automation System, then Sign in.",
    "Tap Create an account. Enter your name, a new email, a password, the same password again, user type Quality Engineer, and the prototype code.",
    "The notice on that screen says that no email or SMS is sent. After success you return to Login. Sign in with the same email and password.",
    "Home shows dashboard counts from PostgreSQL. If you have not loaded issues yet, the lists can be empty. That is a successful connection, not a crash.",
    "Open Suppliers. If you ran the seed after an internal user existed, you should see fictional companies such as ABC Manufacturing.",
    "Open Issues and, if your role allows it, create a quality issue linked to a supplier.",
    "Open Documents. The cards are sample data in the app. The Upload Document button explains that upload from the phone is not enabled. It does not send a file.",
    "To try a real upload, use http://localhost:8000/docs, choose Authorize, sign in, and call POST /api/documents/upload with a small PDF or CSV. Then GET the document and its extraction.",
    "Open AI Analysis, SCAR, 8D or FAIR from an issue. Those screens are previews. They do not call a model and they do not save a report.",
    "Open Profile and log out. You should land on Login again. The token is removed from the phone. The server does not keep a session to revoke.",
]))
add(note("The Login and Registration screens were implemented and covered by API tests. They were not tapped inside Expo Go while this PDF was prepared.", "info"))

# ========== 16 ==========
add(h1("16. API guide"))
add(P(
    "Every path below starts with http://localhost:8000. The JSON from the server uses camelCase, except the token fields access_token, token_type and expires_in, which stay in snake case for OAuth clients. "
    "Swagger at /docs can call the same routes. Use Authorize and put your email in the username field."
))
add(P("GET reads. POST creates or starts an action. PUT replaces the fields you send on an existing row. PATCH updates a smaller piece, such as a status. DELETE soft-deletes a document and is admin-only. There is no general DELETE for suppliers or issues."))
add(h2("16.1 Authentication and health"))
add(table(
    ["Method", "Path", "Purpose", "Auth"],
    [
        ["GET", "/api/health", "API, database, storage and OCR status", "Public"],
        ["GET", "/api/auth/registration-options", "Public roles and active suppliers. Does not return the verification code.", "Public"],
        ["POST", "/api/auth/register", "Create an allowed account", "Public"],
        ["POST", "/api/auth/login", "Email and password, returns a token", "Public"],
        ["POST", "/api/auth/token", "Same login as a form, for Swagger", "Public"],
        ["GET", "/api/auth/me", "Current user and role", "Any signed-in user"],
    ],
    [W * 0.12, W * 0.36, W * 0.34, W * 0.18],
))
add(caption("Table 16. Health and authentication. All of these exist."))
add(h2("16.2 Users, suppliers, issues, dashboard"))
add(table(
    ["Method", "Path", "Purpose", "Who"],
    [
        ["GET, POST", "/api/users", "List or create users", "Admin"],
        ["GET, PUT", "/api/users/{id}", "Read or update one user", "Admin"],
        ["PATCH", "/api/users/{id}/status", "Activate or deactivate", "Admin"],
        ["GET", "/api/suppliers", "List suppliers the caller may see", "Signed in"],
        ["POST", "/api/suppliers", "Create a supplier", "Admin or manager"],
        ["GET", "/api/suppliers/{id}", "Supplier detail", "Signed in, if allowed"],
        ["PUT", "/api/suppliers/{id}", "Update a supplier", "Admin or manager"],
        ["PATCH", "/api/suppliers/{id}/status", "Active, inactive, or suspended", "Admin or manager"],
        ["GET, POST", "/api/quality-issues", "List or create issues", "Create: internal roles"],
        ["GET", "/api/quality-issues/assignees", "Engineers who can be assigned", "Admin or manager"],
        ["GET, PUT", "/api/quality-issues/{id}", "Read or edit one issue", "Edit follows assignment rules"],
        ["PATCH", "/api/quality-issues/{id}/status", "Move the workflow status", "Who may edit that issue"],
        ["PATCH", "/api/quality-issues/{id}/assign", "Set or clear the engineer", "Admin or manager"],
        ["GET", "/api/dashboard", "Counts and recent issues", "Signed in. A supplier user sees only their supplier."],
    ],
    [W * 0.16, W * 0.34, W * 0.28, W * 0.22],
))
add(caption("Table 17. Core management endpoints."))
add(h2("16.3 Documents"))
add(table(
    ["Method", "Path", "Purpose", "Who"],
    [
        ["GET", "/api/documents/options", "Categories and file types", "Signed in"],
        ["GET", "/api/documents", "List documents the caller may see", "Signed in"],
        ["POST", "/api/documents/upload", "Upload one file", "Role rules in permissions.py"],
        ["GET", "/api/documents/{id}", "Metadata", "Signed in, if allowed"],
        ["PATCH", "/api/documents/{id}", "Edit description or links", "Who may manage that document"],
        ["PATCH", "/api/documents/{id}/status", "Archive, restore, or soft-delete", "Manage, delete is admin"],
        ["DELETE", "/api/documents/{id}", "Soft-delete", "Admin"],
        ["POST", "/api/documents/{id}/reprocess", "Run extraction again", "Who may manage it"],
        ["GET", "/api/documents/{id}/extraction", "Extracted text and structure", "Who may view it"],
        ["GET", "/api/documents/{id}/download", "The original file", "Who may view it"],
    ],
    [W * 0.14, W * 0.36, W * 0.26, W * 0.24],
))
add(caption("Table 18. Document API. Implemented on the server. The phone does not call these routes yet."))
add(P("There is no /api/ai route and no /api/reports route. Do not add those paths to a test script and expect them to exist."))

# ========== 17 ==========
add(h1("17. Testing and verification"))
add(h2("17.1 Commands"))
add(P("Backend tests, from the backend folder with the virtual environment on and requirements-dev.txt installed. They create or reuse a database named like your database plus _test. They do not wipe the development database."))
add(code("pytest"))
add(P(
    "On 12 October 2026, pytest was run in this repository and finished with exit code 0. The collector listed 297 tests across the files in backend/tests, including authentication, registration, roles, suppliers, issues, documents, storage and OCR. "
    "That result is for that run on this computer. Run pytest yourself after you change the code."
))
add(P("Mobile checks, from the mobile folder. These do not drive the screens."))
add(code("npm run lint\nnpm run format:check"))
add(P("There is no mobile unit-test script in package.json. Login as the first screen was not verified by an automated UI test."))
add(h2("17.2 Checklist"))
add(table(
    ["Check", "How to see it", "Result while preparing this manual"],
    [
        ["PostgreSQL accepts a connection", "psql, or /api/health", "Health reported the database connected on this machine."],
        ["Migrations", "alembic upgrade head", "0003 was applied on the development database earlier the same day."],
        ["Health", "GET /api/health", "Observed status ok, database connected, storage ready, OCR available."],
        ["Seed creates no demo users", "Inspect seed_demo_data and the tests", "Covered by tests. The command returns zero users."],
        ["Mobile starts", "npm start", "An Expo process was already in use during the work. This manual did not scan the QR code."],
        ["Phone reaches the API", "Sign in from Expo Go", "Not clicked for this manual. The API was reachable at localhost."],
        ["Login and roles", "pytest", "Included in the passing pytest run."],
        ["Document upload", "Swagger or pytest", "Server tests exist and were part of the passing run. The phone button does not upload."],
        ["Bad files rejected", "pytest document validation", "Part of the passing run."],
        ["AI report generated", "Not available", "Not implemented. Do not mark this passed."],
    ],
    [W * 0.24, W * 0.36, W * 0.40],
))
add(caption("Table 19. Only the rows with an observed result were verified. The others say so."))

# ========== 18 ==========
add(h1("18. Common errors and solutions"))
add(table(
    ["What you see", "Likely cause", "What to do"],
    [
        ["psql or createdb not found", "PostgreSQL is not installed or its bin folder is not on PATH.", "Install PostgreSQL 17 and open a new terminal. Run psql --version."],
        ["cannot connect to PostgreSQL", "The server is stopped, or PGUSER or the password is wrong.", "brew services start postgresql@17 on this Mac, then run ./database/setup.sh again."],
        ["Field required: DATABASE_URL or SECRET_KEY", "backend/.env is missing or incomplete.", "Copy .env.example to .env inside backend and fill both values."],
        ["SECRET_KEY placeholder or too short", "The example text is still there, or the key is under 32 characters.", "Generate a new key with the secrets command in Chapter 13 and paste it."],
        ["relation users does not exist", "Migrations were not applied.", "From backend, with the virtual environment on: alembic upgrade head."],
        ["No module named fastapi, or a similar import error", "The virtual environment is off, or pip install was not run.", "source .venv/bin/activate, then pip install -r requirements.txt."],
        ["OCR packages fail, or health says OCR is unavailable", "Python is 3.14, or the first model download failed.", "Use Python 3.13 for OCR, or set OCR_ENABLED=false to run without OCR."],
        ["PaddleOCR is slow the first time", "It is downloading or loading models.", "Wait. Set OCR_WARMUP=true only if you want that work at startup. This was not re-timed for the manual."],
        ["npm engine or install error", "Node.js is older than 20, or node_modules is half-installed.", "Install a current Node.js, delete node_modules, and run npm install again."],
        ["Address already in use, port 8000", "An old API is still running.", "Stop that terminal, or find the process listening on 8000 and stop it, then start uvicorn again."],
        ["Expo port 8081 is in use", "Another Expo server is open.", "Stop the other npm start, then start again."],
        ["Unable to connect to server on the phone", "The API is stopped, the phone is on another network, or the URL points at localhost.", "Keep uvicorn on 0.0.0.0. Use the same Wi-Fi. Leave EXPO_PUBLIC_API_URL empty or set the computer's IP. Restart Expo with --clear after an env change."],
        ["Unsupported file or 415", "The extension is not one of the eight, or the bytes do not match the name.", "Upload a real pdf, xlsx, xls, docx, jpg, jpeg, png or csv."],
        ["File too large", "The file is over MAX_UPLOAD_SIZE_MB.", "Use a smaller file or raise the setting and restart the API."],
        ["Extraction has no text", "The scan is blank, or OCR is off.", "Check OCR_ENABLED and try a clearer image. Empty text can be a valid result."],
        ["Incorrect email or password", "The account does not exist, or the password is wrong. Old seed emails are not created.", "Register a new account or create an admin. Do not use ChangeMe@123."],
        ["Prototype verification code is incorrect", "The code does not match PROTOTYPE_VERIFICATION_CODE.", "Use the value in backend/.env. The example default is 34567."],
        ["Quality Manager accounts require administrator approval", "Public manager registration is off.", "Ask an admin to create the user, or set ALLOW_PUBLIC_MANAGER_REGISTRATION=true and restart the API."],
    ],
    [W * 0.28, W * 0.32, W * 0.40],
))
add(caption("Table 20. Fixes follow the current configuration and error text."))

# ========== 19 ==========
add(h1("19. Security and production deployment"))
add(P(
    "The commands in this manual are for a student's computer. They are not a production deployment. Nothing in the repository describes a live server URL, a cloud account, or a shipped app-store build."
))
add(bullets([
    "Replace the prototype verification code before any real deployment. While it is still 34567, public registration is refused when ENVIRONMENT is production.",
    "Keep SECRET_KEY, DATABASE_URL and INITIAL_ADMIN_SECRET only in backend/.env. That file is git-ignored.",
    "Passwords are hashed with bcrypt. The API responses are tested so they do not contain the hash.",
    "Use HTTPS in front of the API when it leaves your own machine. This repository does not configure a certificate.",
    "A supplier user is limited to one supplier id. Guessing another id returns not found.",
    "Uploads check the extension, the declared type, the file signature, and the size. Macro-enabled Office files and executables are rejected.",
    "CORS_ORIGINS matters for a browser page. The Expo app does not rely on CORS. The example value is http://localhost:8000.",
    "Error responses hide stack traces. DEBUG only adds server logs.",
    "Do not run uvicorn with --reload as the production process. Use a process manager and turn reload off. The exact production command is not provided by the project.",
    "An installed phone app does not contain PostgreSQL or the API. The phone still needs a reachable server, and EXPO_PUBLIC_API_URL must point at that server when the app is built.",
    "Back up both the PostgreSQL database and the backend/storage folder. Copying the database alone loses the files. Copying the files alone loses the metadata.",
    "There is no login rate limit and no password-reset email. Those are known gaps.",
]))

# ========== 20 ==========
add(h1("20. Limitations and future development"))
add(h2("20.1 Completed"))
add(bullets([
    "Four roles, JWT login, registration with a server-side prototype code, and a development-only first-admin command.",
    "Suppliers, quality issues, assignment, status workflow, dashboard, and admin user management.",
    "Phone screens for those areas call the real API.",
    "Server-side document storage, validation, extraction and OCR, with tests.",
]))
add(h2("20.2 Partial"))
add(bullets([
    "The phone can show a Documents tab, but the data is sample data and upload is a placeholder.",
    "Document pickers are installed and unused by the working flow.",
    "Settings and notifications mix real logout with placeholder rows.",
    "README and docs/ROADMAP.md still describe Phase 3 as not built. The backend has moved past that sentence. The phone has not.",
]))
add(h2("20.3 Not built"))
add(bullets([
    "Embeddings, vector search, RAG, and any LLM.",
    "Drafting, editing, approving, exporting, or emailing SCAR, 8D, FAIR, or corrective-action reports.",
    "Redis, Celery, and cloud object storage. The S3 settings are placeholders.",
    "A production hosting setup, an APK build script, and a store listing.",
]))
add(h2("20.4 How later phases would connect"))
add(P(
    "Phase 4 would take the rows already stored in document_extractions, split them into chunks that remember the page or sheet, and retrieve only those chunks as evidence. "
    "Phase 5 would ask a model to draft a SCAR, 8D or FAIR from that evidence, then require a quality engineer to accept or edit the draft before it could be called approved. "
    "That wiring does not exist yet. Building it should not skip the human review, and it should not let the model invent a number that was not extracted."
))

# ========== 21 ==========
add(h1("21. Glossary"))
terms = [
    ("API", "A set of HTTP addresses a program can call. This project's API is the FastAPI server."),
    ("Backend", "The Python server and the database. Users do not open it as a screen."),
    ("Frontend", "The screens on the phone. This project uses React Native."),
    ("React Native", "A way to write mobile screens in JavaScript."),
    ("Expo", "Tools that run a React Native app in Expo Go without building an installer first."),
    ("FastAPI", "The Python framework that defines /api routes and the Swagger page."),
    ("PostgreSQL", "The database that stores rows of users, suppliers, issues and document descriptions."),
    ("SQLAlchemy", "The Python library that reads and writes those rows."),
    ("Alembic", "The tool that creates and updates the tables in order."),
    ("JWT", "A signed token the phone sends to prove who is logged in. It is not the password."),
    ("OCR", "Reading letters from a picture or a scanned page."),
    ("NLP", "Software that handles human language. Planned, not running, for the analysis phase."),
    ("LLM", "A large language model that can draft text. Not connected."),
    ("Embedding", "Numbers that represent a piece of text for similarity search. Not implemented."),
    ("RAG", "Drafting an answer only from retrieved evidence. Planned."),
    ("pgvector", "A PostgreSQL add-on for vector search. Not installed."),
    ("REST", "The style of API used here: URLs plus GET, POST, PUT, PATCH and DELETE."),
    ("JSON", "The text format of API requests and responses."),
    ("Environment variable", "A setting outside the code, usually in a .env file."),
    ("Virtual environment", "A private Python package folder named .venv."),
    ("Migration", "A numbered change to the database structure."),
    ("SCAR", "A formal request that a supplier correct a quality problem."),
    ("8D", "An eight-step problem-solving report."),
    ("FAIR", "A report that the first articles match the drawing."),
    ("Corrective action", "The change made so a defect does not happen again."),
    ("Quality engineer", "The person who records issues and checks evidence."),
    ("Supplier quality", "How well a supplier's parts meet the specification."),
]
for term, meaning in terms:
    add(P(f"<b>{term}.</b> {meaning}"))

# ========== Appendix A ==========
add(h1("Appendix A. Command reference"))
add(table(
    ["Group", "Command", "Where", "What it does"],
    [
        ["Prerequisites", "node -v and python3 --version", "Any folder", "Show the tool versions."],
        ["PostgreSQL", "brew services start postgresql@17", "Any folder on this Mac", "Start the database server."],
        ["PostgreSQL", "psql --version", "Any folder", "Confirm the client is on PATH."],
        ["PostgreSQL", "./database/setup.sh", "Repository root", "Create the empty database if needed."],
        ["Backend", "python3 -m venv .venv", "backend", "Create the private Python folder."],
        ["Backend", "source .venv/bin/activate", "backend", "Turn that folder on. macOS or Linux."],
        ["Backend", "pip install -r requirements.txt", "backend, venv on", "Install the API packages."],
        ["Backend", "pip install -r requirements-dev.txt", "backend, venv on", "Install pytest as well."],
        ["Backend", "cp .env.example .env", "backend", "Create the local settings file."],
        ["Migrations", "alembic upgrade head", "backend, venv on", "Create or update tables."],
        ["Demo data", "python -m app.seed", "backend, venv on", "Add missing sample suppliers and, if allowed, issues. Creates no users."],
        ["Demo data", "python -m app.reset_demo_users --confirm", "backend, venv on", "Delete only the seven old demo emails."],
        ["Demo data", "python -m app.bootstrap_admin ...", "backend, venv on", "Create the first admin. See Chapter 15."],
        ["API", "uvicorn app.main:app --reload --host 0.0.0.0", "backend, venv on", "Start the API for a phone on the same network."],
        ["Mobile", "npm install", "mobile", "Download JavaScript packages."],
        ["Mobile", "cp .env.example .env", "mobile", "Optional API address override."],
        ["Mobile", "npm start", "mobile", "Start Expo."],
        ["Mobile", "npm start -- --clear", "mobile", "Start Expo again after an env change."],
        ["Testing", "pytest", "backend, venv on", "Run the API test suite."],
        ["Testing", "npm run lint", "mobile", "Check JavaScript."],
        ["Trouble", "Visit /api/health", "Browser", "See whether the API and database are up."],
    ],
    [W * 0.16, W * 0.40, W * 0.18, W * 0.26],
))
add(caption("Table 21. Commands used to install, run and check the project."))

# ========== Appendix B ==========
add(h1("Appendix B. Environment variables"))
add(P("Copy the example files. Do not commit the copies that contain real values. Defaults below are the example-file defaults, not a live secret."))
add(h2("B.1 backend/.env"))
add(table(
    ["Variable", "Required", "Example or default", "Sensitive"],
    [
        ["APP_NAME", "No", "Supplier Quality AI API", "No"],
        ["APP_VERSION", "No", "0.3.0", "No"],
        ["DEBUG", "No", "true in the example. Logs only.", "No"],
        ["ENVIRONMENT", "No", "development. production blocks seed, reset, and bootstrap.", "No"],
        ["DATABASE_URL", "Yes", "postgresql://user:password@localhost:5432/supplier_quality_ai", "Yes"],
        ["SECRET_KEY", "Yes", "A random hex string of at least 32 characters", "Yes"],
        ["ALGORITHM", "No", "HS256", "No"],
        ["ACCESS_TOKEN_EXPIRE_MINUTES", "No", "60", "No"],
        ["BCRYPT_ROUNDS", "No", "12", "No"],
        ["ALLOW_PUBLIC_REGISTRATION", "No", "true", "No"],
        ["ALLOW_PUBLIC_MANAGER_REGISTRATION", "No", "false", "No"],
        ["PROTOTYPE_VERIFICATION_CODE", "No", "34567 until you change it", "Treat as sensitive outside a classroom"],
        ["INITIAL_ADMIN_SECRET", "Only for bootstrap", "Empty until you set it", "Yes"],
        ["CORS_ORIGINS", "No", "http://localhost:8000", "No"],
        ["SEED_USER_PASSWORD", "No", "ChangeMe@123, unused by seed", "Do not rely on it"],
        ["MAX_UPLOAD_SIZE_MB", "No", "25", "No"],
        ["STORAGE_PROVIDER", "No", "local", "No"],
        ["STORAGE_PATH", "No", "./storage", "No"],
        ["OCR_ENABLED", "No", "true", "No"],
        ["OCR_WARMUP", "No", "false", "No"],
        ["OCR_MIN_CHARS_PER_PAGE", "No", "25", "No"],
        ["OCR_MAX_PDF_PAGES", "No", "25", "No"],
        ["S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY, S3_SECRET_KEY", "No", "Empty. Unused while storage is local.", "Yes, if you fill them"],
    ],
    [W * 0.34, W * 0.16, W * 0.32, W * 0.18],
))
add(caption("Table 22. Backend settings from backend/.env.example and backend/app/core/config.py. Further OCR and extraction limits have code defaults and are not all in the example file."))
add(h2("B.2 mobile/.env"))
add(table(
    ["Variable", "Required", "Default", "Sensitive"],
    [
        ["EXPO_PUBLIC_API_URL", "No", "Empty, which means auto-detect", "No. It is a URL, not a password."],
        ["EXPO_PUBLIC_API_PORT", "No", "8000", "No"],
    ],
    [W * 0.32, W * 0.16, W * 0.26, W * 0.26],
))
add(caption("Table 23. Mobile settings. Expo reads EXPO_PUBLIC_ variables when the bundle is built, so restart Expo after a change."))
add(P(
    "Other settings exist only as code defaults, including BCRYPT limits already listed, EXTRACT_MAX_PDF_PAGES (500), EXTRACT_MAX_ROWS_PER_SHEET (5000), EXTRACT_MAX_TEXT_CHARS (2000000), and MAX_ARCHIVE_UNCOMPRESSED_MB (250). They can be overridden by environment variables of the same name because pydantic-settings reads them, even when they are absent from the example file."
))

# ========== Appendix C ==========
add(h1("Appendix C. Final setup checklist"))
add(table(
    ["Step", "Done when"],
    [
        ["PostgreSQL is installed and running", "psql --version prints a version and the server accepts a connection."],
        ["Empty database exists", "./database/setup.sh says the database exists or was created."],
        ["Virtual environment is on", "The prompt shows (.venv)."],
        ["Python packages are installed", "pip install -r requirements.txt finishes without an error."],
        ["backend/.env exists", "DATABASE_URL and SECRET_KEY are real values, not the example placeholders."],
        ["Tables exist", "alembic upgrade head finishes, and /api/health does not say the users table is missing."],
        ["An account exists", "bootstrap_admin printed a success line, or registration returned you to Login."],
        ["Sample suppliers exist if you want them", "python -m app.seed printed a supplier count and did not print demo passwords as working logins."],
        ["API is running", "http://localhost:8000/api/health loads."],
        ["Mobile packages are installed", "npm install finished in the mobile folder."],
        ["Expo is running", "A QR code is visible in Terminal 2."],
        ["The phone can sign in", "A new account opens the dashboard. Logout returns to Login."],
        ["You know what is not finished", "Documents on the phone are samples. AI and generated reports are previews."],
    ],
    [W * 0.40, W * 0.60],
))
add(caption("Table 24. A new developer can tick these in order."))
add(P(
    "End of the manual. Application version 0.3.0. Manual version 1.0, prepared 12 October 2026 from the source files in this repository."
))


def main():
    doc = ManualDoc(
        OUT,
        pagesize=A4,
        title="SQP-DAS Complete Project Manual",
        author="SQP-DAS project manual",
    )
    frame_cover = Frame(LEFT, BOTTOM, CONTENT_W, PAGE_H - TOP - BOTTOM, id="cover", showBoundary=0)
    frame_body = Frame(LEFT, BOTTOM + 6 * mm, CONTENT_W, PAGE_H - TOP - BOTTOM - 8 * mm, id="body", showBoundary=0)
    doc.addPageTemplates(
        [
            PageTemplate(id="cover", frames=[frame_cover], onPage=draw_cover),
            PageTemplate(id="body", frames=[frame_body], onPage=draw_page),
        ]
    )
    doc.multiBuild(story)


if __name__ == "__main__":
    main()
