# Supplier Quality AI

**AI-Powered Supplier Quality Response and Document Automation System** — a mobile app for
quality engineers to track supplier quality issues and (in later phases) analyse supporting
documents and generate SCAR, 8D and FAIR reports with AI assistance.

> **Current status: Phase 2 — Authentication & core management.**
> The mobile app signs in against a real FastAPI backend (JWT), enforces role-based access, and
> reads and writes suppliers, quality issues, users and the dashboard in PostgreSQL
> (`React Native → REST → FastAPI → PostgreSQL`). Document upload, OCR, AI analysis and
> SCAR / 8D / FAIR generation are **not** built yet; those buttons say *"Coming in Phase N"*
> instead of faking results.

## Architecture

```
┌──────────────────┐   HTTP/JSON    ┌──────────────────┐   SQLAlchemy   ┌──────────────┐
│  mobile/         │ ─────────────▶ │  backend/        │ ─────────────▶ │  PostgreSQL  │
│  React Native    │  Bearer JWT    │  FastAPI         │   psycopg      │  database    │
│  (Expo)          │ ◀───────────── │  /api/*          │ ◀───────────── │  supplier_   │
└──────────────────┘                └──────────────────┘                │  quality_ai  │
                                                                         └──────────────┘
```

```
.
├── mobile/      React Native (JavaScript) app — Expo, React Navigation, Axios, expo-secure-store
├── backend/     Python FastAPI service — Uvicorn, Pydantic, SQLAlchemy, Alembic, pytest
├── database/    PostgreSQL setup script (tables are created by Alembic migrations)
├── docs/        Architecture, API reference, UI guide and phase roadmap
├── .env.example Overview of all environment variables
└── README.md
```

## Roles

| Role | Can do |
| --- | --- |
| `ADMIN` | Everything below, plus create / edit / (de)activate users. |
| `QUALITY_MANAGER` | Manage suppliers, see all issues, change issue status, assign engineers. |
| `QUALITY_ENGINEER` | See the dashboard and suppliers, create issues, edit and change the status of issues **assigned to them**. |
| `SUPPLIER_USER` | See only their own supplier and that supplier's issues. |

These rules are enforced **by the backend** on every request; the app only hides controls the user
cannot use. Public self-registration can never create a privileged role (it creates an unlinked
`SUPPLIER_USER` that sees nothing until an admin links it).

## Prerequisites

| Tool | Version used | Notes |
| --- | --- | --- |
| Node.js | 20+ (tested on 26) | with npm |
| Python | 3.11+ (tested on 3.14) | |
| PostgreSQL | 14+ (tested on 17) | `brew install postgresql@17` on macOS |
| Expo Go app *or* Android emulator | — | Expo Go on a phone is the quickest way to try the app |

## Quick start

Run each step from the repository root. Use separate terminals for the backend and the mobile app.

### 1. Database

```bash
brew services start postgresql@17        # or start PostgreSQL however you normally do
./database/setup.sh                      # creates the empty `supplier_quality_ai` database
```

No password is hard-coded anywhere. `DATABASE_URL` in `backend/.env` decides who connects
(see [database/README.md](database/README.md) for username/password setups).

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env`: set `DATABASE_URL` for your machine and generate a **required** JWT secret:

```bash
openssl rand -hex 32                     # paste the output as SECRET_KEY in backend/.env
```

The API refuses to start without a `SECRET_KEY` of at least 32 characters.

Create the tables, load the development sample data and run the API:

```bash
alembic upgrade head                     # create / update the schema
python -m app.seed                       # sample suppliers; issues once an internal user exists
uvicorn app.main:app --reload --host 0.0.0.0
```

Then check:

- Health: <http://localhost:8000/api/health>
- Swagger UI: <http://localhost:8000/docs> — click **Authorize**, sign in with an account below, and every
  protected endpoint can be tried from the browser.

`--host 0.0.0.0` lets a physical phone on your Wi-Fi reach the API. For emulator-only use you can omit it.

#### Accounts

The app opens on **Login**. **Create an account** registers a Quality Engineer, or a Supplier User
linked to an active supplier. The prototype verification code defaults to `34567` (`PROTOTYPE_VERIFICATION_CODE`).
It is checked only by the API. It is not an email or SMS code, and it must be replaced before any real deployment.
Production refuses public registration while the value is still `34567`.

Quality Manager registration stays closed unless `ALLOW_PUBLIC_MANAGER_REGISTRATION=true`. Admin registration
is never public. Create the first administrator only when none exists:

```bash
# in backend/.env: INITIAL_ADMIN_SECRET=<output of openssl rand -hex 16>
python -m app.bootstrap_admin \
  --email you@college.example \
  --full-name "Your Name" \
  --password "a password with letters and a number" \
  --secret "$INITIAL_ADMIN_SECRET"
```

Old development logins (`admin@orionauto.example` and the six other seed emails) are removed, without
deleting suppliers, issues or documents, by:

```bash
python -m app.reset_demo_users --confirm
```

That command refuses to run when `ENVIRONMENT=production` and does nothing without `--confirm`.
`python -m app.seed` does not create those accounts again.

### 3. Mobile app

```bash
cd mobile
npm install
cp .env.example .env                     # optional; defaults work for most setups
npm start                                # opens the Expo dev server
```

Press `a` for an Android emulator, or scan the QR code with **Expo Go** on a phone connected to the same
Wi-Fi, then sign in with one of the accounts above. The session is kept in the device keystore
(`expo-secure-store`), so the app opens straight to the dashboard next time until the token expires.

#### Which backend URL does the app use?

By default the app auto-detects it, so usually no configuration is needed:

| Where the app runs | URL used |
| --- | --- |
| Expo Go on a physical device | `http://<your computer's LAN IP>:8000` (taken from the Expo dev server) |
| Android emulator | `http://10.0.2.2:8000` |
| iOS simulator | `http://localhost:8000` |

Override it with `EXPO_PUBLIC_API_URL` in `mobile/.env` (for example `http://192.168.1.20:8000`).
Restart `npm start` after changing env files.

## Database migrations (Alembic)

```bash
cd backend
alembic upgrade head                     # apply all migrations
alembic current                          # show the applied revision
alembic revision --autogenerate -m "describe change"   # after changing a model; review the result!
alembic downgrade -1                     # undo the last migration
alembic check                            # fails if models and migrations have drifted
```

Migration `0001` creates `users`, `suppliers`, `quality_issues` and the issue-number sequence. If the
database already holds **Phase 1** tables, it renames them to `phase1_*` (data preserved) instead of
dropping anything; `downgrade` restores them. See [backend/README.md](backend/README.md).

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The tests (auth, authorization matrix, users, suppliers, issues, dashboard, error handling) run against a
real PostgreSQL database named `<your database>_test`, created and rebuilt automatically; your development
database is never touched.

## What is in Phase 2

- **Backend:** registration (no privilege escalation), login, JWT, `GET /api/auth/me`, bcrypt passwords,
  role-based dependencies, users (admin), suppliers, quality issues with a status workflow, assignment,
  server-side search / filter / pagination, a real dashboard, Alembic, seed data, Swagger with Bearer auth.
- **Mobile:** real login, secure token storage, session restore, 401 handling (back to Login), role-aware
  screens, supplier and issue forms, status change and assignment, admin user management, pull-to-refresh,
  loading / empty / error states.
- **Still mock data (later phases):** Documents, Notifications and the AI Analysis / Reports / SCAR / 8D / FAIR /
  Corrective Action workspaces.
- **Not in Phase 2 (by design):** AI/LLM, RAG, embeddings, pgvector, OCR, PDF/Excel extraction, report
  generation, Celery, Redis, cloud deployment. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Known limitations

- No login rate limiting or account lockout, no token refresh, and logout only forgets the token on the
  device (tokens are stateless and expire after `ACCESS_TOKEN_EXPIRE_MINUTES`).
- No password reset or change-password flow; an admin sets passwords.
- Primary keys are integers (not UUIDs); an issue's supplier cannot be changed after creation.
- Dates in forms are typed as `YYYY-MM-DD` (no date picker yet).
- Public registration uses a fixed prototype verification code (`34567` by default). Replace it before any real deployment. Logout only forgets the token on the device.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — components, auth flow, design decisions
- [docs/API.md](docs/API.md) — endpoints, roles and response shapes
- [docs/MOBILE_UI.md](docs/MOBILE_UI.md) — screens, navigation, design system
- [docs/ROADMAP.md](docs/ROADMAP.md) — what each phase adds
- [backend/README.md](backend/README.md), [mobile/README.md](mobile/README.md), [database/README.md](database/README.md)

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Backend exits with *Field required: SECRET_KEY* / *DATABASE_URL* | Create `backend/.env` from `backend/.env.example` and fill both in. |
| `SECRET_KEY` error mentioning `replace_with` | You left the placeholder; run `openssl rand -hex 32` and paste the result. |
| `relation "users" does not exist` | Run `alembic upgrade head` in `backend/`. |
| App shows *Unable to connect to server* on a phone | Start uvicorn with `--host 0.0.0.0`, keep phone and computer on the same Wi-Fi, allow Python through the firewall, or set `EXPO_PUBLIC_API_URL`. |
| Login says *Incorrect email or password* | Register from the app, or create the first admin with `python -m app.bootstrap_admin`. Demo seed emails no longer sign in. |
| `/api/health` returns `"status":"degraded"` | The API is up but PostgreSQL is not reachable — check the server is running and `DATABASE_URL`. |
| Emulator cannot reach the API | The emulator's `localhost` is itself; the app uses `10.0.2.2` automatically, or set `EXPO_PUBLIC_API_URL`. |
| Env change not picked up | Restart Expo with `npm start -- --clear`. |
