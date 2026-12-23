# Architecture

## System overview

```
Mobile app (Expo / React Native)
   │  Axios, JSON over HTTP, Authorization: Bearer <JWT>
   ▼
FastAPI  ── routes (thin) ── services (queries / rules) ── SQLAlchemy models
   │            │                                              │ psycopg 3
   │            └─ core/permissions.py (who may do what)       ▼
   └─ deps.py: get_current_user / require_*                PostgreSQL  ◀── Alembic migrations
```

Everything the app does travels this one path. The Backend Status indicator exercises all of it:
`GET /api/health` runs `SELECT 1` against PostgreSQL, so *API Connected + Database Connected* means
React Native → REST → FastAPI → PostgreSQL works.

## Backend

| Layer | Folder | Responsibility |
| --- | --- | --- |
| Routes | `app/api/routes/` | HTTP concerns only: parameters, the permission dependency, call a service, return a schema. |
| Dependencies | `app/api/deps.py` | `get_current_user` and `require_admin` / `require_quality_manager` / `require_quality_engineer`. |
| Services | `app/services/` | Queries and business rules: auth, users, suppliers, issues, status workflow, dashboard, seed. |
| Permissions | `app/core/permissions.py` | The single definition of role sets and record-level rules (may this user see / edit this record). |
| Schemas | `app/schemas/` | Pydantic request/response models. `CamelModel` emits camelCase JSON; text fields are trimmed and length-limited. |
| Models | `app/models/` | SQLAlchemy 2.x declarative models: `User`, `Supplier`, `QualityIssue`. |
| Core | `app/core/` | `Settings` (environment, validated), `security` (bcrypt + JWT), `errors` (consistent error bodies). |
| Database | `app/database/` | Engine (`pool_pre_ping`), session factory, `get_db`, connectivity check. |
| Migrations | `alembic/` | The only thing that creates or changes tables. |

### Data model

```
suppliers 1 ──── * users            (users.supplier_id, only for SUPPLIER_USER)
suppliers 1 ──── * quality_issues   (quality_issues.supplier_id, fixed after creation)
users     1 ──── * quality_issues   (assigned_engineer_id, created_by_id, updated_by_id)
```

Roles, statuses and severities are stored as strings validated in code, so adding a value is not an
`ALTER TYPE`. Issue numbers (`QIR-<year>-NNN`) come from the sequence `issue_number_seq`, so concurrent inserts
cannot collide. Suppliers and users are deactivated rather than deleted so history stays intact.

### Authentication flow

```
Login screen ──POST /auth/login {email,password}──▶ verify bcrypt hash (constant-ish time for unknown users)
             ◀── { access_token, expires_in, user } ──   │ sign JWT: sub=user id, exp, iat
store token in expo-secure-store; set it on the Axios instance
every request ── Authorization: Bearer … ──▶ get_current_user:
                 verify signature + expiry (algorithm pinned) → load user from DB → reject if missing/inactive (401)
                 → require_* role check (403) → record-level check in the service (404 if not visible)
401 on a request that carried the current token ─▶ app clears the token, shows "session expired", returns to Login
App start: Splash → read token → GET /auth/me → Main (valid) or Login (missing/invalid/expired)
```

Design decisions:

- **Authorization is server-side, always.** The app hides controls the user cannot use, but every endpoint
  enforces the rule again. The issue detail response carries `permissions` and `allowedStatuses`, so the UI
  follows the backend instead of duplicating it.
- **Role and `is_active` are read from the database on every request**, not trusted from the token, so changes
  apply immediately and a deactivated user's token stops working.
- **Hidden means 404.** A record the caller may not see is reported as not found, not forbidden.
- **No privilege escalation.** Public registration can create a Quality Engineer, or a Supplier User linked to an active supplier. Quality Manager requires `ALLOW_PUBLIC_MANAGER_REGISTRATION`. Admin is never public; the first administrator is created with `python -m app.bootstrap_admin`. Other roles are assigned by admins. Admins cannot deactivate or re-role themselves.
- **Environment-only configuration.** `DATABASE_URL` and `SECRET_KEY` have no defaults; a weak or placeholder
  secret stops start-up. No credentials in source.
- **Resilient start-up.** If PostgreSQL is down the API still starts and `/api/health` reports `degraded`;
  data endpoints return `503` with a clear message.
- **Safe errors.** One error shape (`{detail}` + field errors for 422). Unexpected exceptions return a generic
  `500`; tracebacks and SQL stay in the server log. (`FastAPI(debug=True)` is deliberately never used because
  it would return tracebacks to clients; `DEBUG` only raises log verbosity.)
- **Real-database tests.** The suite runs against a throwaway PostgreSQL database built by the Alembic
  migrations, so it exercises the real constraints, sequences and queries.

## Mobile

```
App.js ─ SafeAreaProvider ─ AuthProvider ─ AppNavigator
                                             ├─ Splash        (while AuthContext.isLoading: session check)
                                             ├─ Auth stack    (Login)                  when signed out
                                             └─ Main stack    (Tabs + pushed screens)  when signed in
```

- **Auth-driven navigation.** `AppNavigator` picks the stack from `AuthContext`, so signing in or out (or a 401)
  switches stacks without manual `navigate` calls and Back can never return to a protected screen.
- **Token handling.** `services/tokenStorage.js` keeps the JWT in `expo-secure-store` (Keychain / Keystore). If
  secure storage is unavailable it falls back to memory only — never to plain storage. The user profile is not
  cached: it is re-fetched from `/auth/me` on start-up.
- **One networking layer.** A single Axios instance in `services/api.js` attaches the Bearer token, normalises
  failures into `ApiError` (`network`, `timeout`, `server`, `not_found`, `invalid_response`, `unauthorized`,
  `forbidden`, `conflict`, `validation`) and carries field errors from 422 responses. A 401 triggers logout only
  when the failing request used the *current* token, so a late response from an old session cannot sign out a new one.
- **Data access in one place.** Screens call `dataService` through `useAsync` / `usePagedQuery`. Lists use
  server-side search, filters and pagination (debounced). `useReloadOnFocus` refreshes a list after returning
  from a form.
- **Role-aware UI.** `utils/permissions.js` only decides which buttons to show; the backend is authoritative.
- **Never crash when the backend is down.** Every screen handles loading, error + retry, and empty states and shows
  "Unable to connect to server. Please check your network connection." for connection failures.
- **Mock data only for later phases.** Documents and Notifications remain mock (`utils/mockData.js`); Auth,
  Dashboard, Suppliers, Quality Issues and Users are real.
- **Design system.** `constants/colors.js` (primary `#0B4F9F`), `typography.js`, `layout.js` and `status.js` hold
  every colour, size and status mapping. `AppText` caps font scaling at 1.3×.

## Security posture (Phase 2)

Implemented: bcrypt password hashing, signed expiring JWTs, server-side RBAC with record-level checks, supplier
data isolation, validated input, generic error messages, secrets only in environment variables, no secrets in
logs or API responses, Bearer scheme in Swagger.

Not implemented yet (do before exposing this beyond a trusted network): HTTPS termination, login rate
limiting / lockout, refresh tokens and server-side token revocation, password reset / change, audit log of
logins, and removal of the shared development password.

## Extension points for later phases

| Need | Where it plugs in |
| --- | --- |
| New resources (documents, reports, corrective actions) | Model + Alembic migration + schema + service + route module registered in `api/router.py`; permission rules in `core/permissions.py`; a function in `dataService.js` |
| New role or permission | `models/enums.py` (`Role`), `core/permissions.py`, `require_*` in `api/deps.py`, mobile `utils/permissions.js` |
| New issue status | `models/enums.py`, `services/issue_workflow.py`, mobile `constants/status.js` |
| Screens that show "Coming in Phase N" | Existing screen files and `utils/comingSoon.js` call sites |
| Schema changes | `alembic revision --autogenerate`, review, `alembic upgrade head` |
