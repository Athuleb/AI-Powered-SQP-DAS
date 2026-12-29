# Backend — FastAPI

REST API for Supplier Quality AI. Python, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2, Alembic,
PostgreSQL (psycopg 3), PyJWT and bcrypt for authentication, pytest for tests.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # set DATABASE_URL and SECRET_KEY (openssl rand -hex 32)

alembic upgrade head            # create / update the tables
python -m app.seed              # optional: development sample data
uvicorn app.main:app --reload   # add --host 0.0.0.0 to allow phones on your network
```

- Health: <http://localhost:8000/api/health>
- Swagger UI: <http://localhost:8000/docs> (ReDoc at `/redoc`). Use **Authorize** to sign in; the Bearer
  token is then sent with every request you try.

The PostgreSQL database must exist first: run `../database/setup.sh`.

## Configuration (`.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | **required** | `postgresql://user[:password]@host:5432/supplier_quality_ai` (converted to the psycopg 3 driver automatically) |
| `SECRET_KEY` | **required** | JWT signing key, at least 32 characters. The app refuses to start with a missing, short or `replace_with…` placeholder value. Generate: `openssl rand -hex 32` |
| `ALGORITHM` | `HS256` | JWT algorithm (`HS256` / `HS384` / `HS512`). The algorithm is pinned when decoding. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime. There is no refresh token: users sign in again after expiry. |
| `BCRYPT_ROUNDS` | `12` | bcrypt work factor (4–16). |
| `ENVIRONMENT` | `development` | `production` additionally blocks the demo seed. |
| `ALLOW_PUBLIC_REGISTRATION` | `true` | Set `false` to disable `POST /api/auth/register`. |
| `ALLOW_PUBLIC_MANAGER_REGISTRATION` | `false` | Allow public Quality Manager registration. Admin stays closed. |
| `PROTOTYPE_VERIFICATION_CODE` | `34567` | Fixed prototype code checked only on the server. Replace before a real deployment. |
| `INITIAL_ADMIN_SECRET` | empty | Required by `python -m app.bootstrap_admin`. |
| `SEED_USER_PASSWORD` | `ChangeMe@123` | No longer used to create accounts. |
| `CORS_ORIGINS` | empty | Comma-separated browser origins. Expo Web at `http://localhost:8081` and private LAN pages on port 8081 are also allowed. Native apps do not need CORS. |
| `APP_NAME` / `APP_VERSION` | see `.env.example` | Shown in `/docs` and `/api/health` |
| `DEBUG` | `false` | Verbose **server-side** logging only. It never changes what clients see. |

The app fails fast with a clear message if a required value is missing. No credentials are in the code.

## Layout

```
app/
├── main.py              App factory: lifespan (DB connectivity check), CORS, error handlers, router
├── seed.py              CLI: python -m app.seed [--reset]
├── api/
│   ├── deps.py          get_current_user, require_admin / _quality_manager / _quality_engineer
│   ├── router.py        Combines route modules under /api
│   └── routes/          health, auth, users, suppliers, quality_issues, dashboard
├── core/
│   ├── config.py        Settings from the environment (pydantic-settings) with validation
│   ├── security.py      bcrypt hashing, password rules, JWT create / decode
│   ├── permissions.py   The one place that says who may do what (role sets + record checks)
│   └── errors.py        ServiceError types → consistent JSON errors
├── database/            Declarative Base, engine, SessionLocal, get_db
├── models/              SQLAlchemy models: User, Supplier, QualityIssue (+ enums, mixins)
├── schemas/             Pydantic request / response models (camelCase JSON)
└── services/            Business logic: auth, users, suppliers, quality issues, workflow, dashboard, seed
alembic/                 Migrations (0001_users_suppliers_quality_issues)
tests/                   pytest suite (real PostgreSQL)
```

Routes stay thin: they declare the permission dependency, call a service and return a schema.

## Authentication and authorization

1. `POST /api/auth/login` verifies the bcrypt hash and returns `{ access_token, token_type, expires_in, user }`.
   Unknown e-mail and wrong password give the same `401` (and take comparable time); an inactive account gets `403`.
2. Clients send `Authorization: Bearer <token>`. `get_current_user` validates signature and expiry and then
   **loads the user from the database on every request**. Role and `is_active` therefore take effect
   immediately: a deactivated user's still-valid token is rejected with `401`.
3. Endpoint-level checks use the `require_*` dependencies; record-level checks (may *this* engineer edit
   *this* issue, may *this* supplier user see *this* supplier) live in `core/permissions.py`.
4. Records a user may not see answer `404`, not `403`, so ids cannot be probed.
5. The issue detail response includes `permissions` (`canEdit`, `canChangeStatus`, `canAssign`) and
   `allowedStatuses`, so the mobile app never re-implements the rules.

Passwords: minimum 8 characters, at most 72 bytes (bcrypt's limit), at least one letter and one digit.
Password hashes are never returned by any endpoint or written to logs.

## Quality-issue status workflow

Defined once in `app/services/issue_workflow.py`:

```
OPEN → UNDER_REVIEW → CONTAINMENT → CORRECTIVE_ACTION → VERIFICATION → CLOSED
         ↘ REJECTED                                      ↩ back to CORRECTIVE_ACTION if verification fails
```

`CLOSED` and `REJECTED` can be re-opened to `OPEN`. An invalid transition returns `409` listing the allowed
statuses. Issue numbers (`QIR-2026-014`) come from a PostgreSQL sequence, so concurrent requests cannot collide.

## Errors

Every error is JSON with a `detail` string: `400` bad request, `401` not authenticated, `403` forbidden,
`404` not found, `409` conflict (duplicate / invalid transition), `422` validation (also carries
`errors: [{field, message}]`), `503` database unavailable, `500` unexpected. A `500` never contains a
stack trace or SQL — details go to the server log only.

## Behaviour worth knowing

- **Starts without a database.** If PostgreSQL is unreachable the API still boots, logs an error and
  `/api/health` answers `{"status":"degraded","database":"disconnected"}`. Other endpoints return `503`.
- **No `create_all`.** Alembic owns the schema; the app never creates or alters tables itself.
- **Dashboard numbers come from SQL** on every request. For supplier users they are scoped to their supplier.

## Alembic

```bash
alembic upgrade head      # apply
alembic current           # applied revision
alembic downgrade -1      # undo one migration
alembic check             # fails if the models and migrations disagree
alembic revision --autogenerate -m "describe change"   # then review the generated file
```

`0001` never drops Phase 1 data: legacy `users` / `suppliers` / `quality_issues` tables, if present, are renamed
to `phase1_*` together with their indexes and sequences; `downgrade` renames them back.

## Seed data (development only)

```bash
python -m app.seed                         # suppliers; issues only after an internal user exists
python -m app.reset_demo_users --confirm   # delete the old demo logins; keep suppliers, issues, documents
python -m app.bootstrap_admin --email … --full-name … --password … --secret …
```

`app.seed` does not create user accounts and refuses `--reset` (that flag used to wipe tables).
`reset_demo_users` and `bootstrap_admin` refuse to run when `ENVIRONMENT=production`.
Sample suppliers include inactive `SUP-007` and suspended `SUP-008`, which are not offered at registration.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

127 tests covering registration and login, token handling, the full role × endpoint matrix, supplier-user data
isolation, users, suppliers, issues (filters, pagination, workflow, assignment), the dashboard, and error
formatting. They use a real PostgreSQL database named `<DATABASE_URL's database>_test` (created and rebuilt via
Alembic automatically; override with `TEST_DATABASE_URL`). The suite refuses to run against any database whose
name does not end in `_test`.

See [../docs/API.md](../docs/API.md) for endpoint details.
