# API reference

Base URL `http://localhost:8000` · all endpoints under `/api` · JSON uses **camelCase** (except the OAuth token
envelope, below) · interactive docs at `/docs` (Swagger UI, with an **Authorize** button) and `/redoc`.

Dates are `YYYY-MM-DD`; timestamps are ISO-8601. Roles, statuses and severities are upper-case strings.

## Authentication

Obtain a token from `POST /api/auth/login`, then send it on every protected request:

```
Authorization: Bearer <access_token>
```

Tokens are JWTs (signed with `SECRET_KEY`, algorithm `ALGORITHM`, lifetime `ACCESS_TOKEN_EXPIRE_MINUTES`). The
server reloads the user on each request, so role changes and deactivation apply immediately. There is no refresh
token; after expiry the client signs in again.

## Endpoints and who may call them

`●` allowed · `○` allowed with limits (see notes) · `–` forbidden (403). "Public" needs no token.

| Method | Path | Admin | Quality Manager | Quality Engineer | Supplier User | Notes |
| --- | --- | :-: | :-: | :-: | :-: | --- |
| GET | `/api/health` | public | | | | API + database status |
| GET | `/api/auth/registration-options` | public | | | | Roles and active suppliers. Does not return the verification code |
| POST | `/api/auth/register` | public | | | | Engineer, or supplier user linked to an active supplier. Admin is rejected |
| POST | `/api/auth/login` | public | | | | JSON body → token |
| POST | `/api/auth/token` | public | | | | Form-encoded variant used by Swagger's Authorize |
| GET | `/api/auth/me` | ● | ● | ● | ● | The current user |
| GET | `/api/dashboard` | ● | ● | ● | ○ | Supplier users get numbers for their supplier only |
| GET | `/api/suppliers` | ● | ● | ● | ○ | Supplier users get only their own supplier |
| GET | `/api/suppliers/{id}` | ● | ● | ● | ○ | Own supplier only (else 404) |
| POST | `/api/suppliers` | ● | ● | – | – | |
| PUT | `/api/suppliers/{id}` | ● | ● | – | – | Partial update |
| PATCH | `/api/suppliers/{id}/status` | ● | ● | – | – | Activate / deactivate / suspend |
| GET | `/api/quality-issues` | ● | ● | ● | ○ | Supplier users: own supplier's issues only |
| GET | `/api/quality-issues/assignees` | ● | ● | – | – | Engineers available for assignment |
| POST | `/api/quality-issues` | ● | ● | ● | – | Engineers' issues are auto-assigned to themselves |
| GET | `/api/quality-issues/{id}` | ● | ● | ● | ○ | Includes `permissions` + `allowedStatuses` |
| PUT | `/api/quality-issues/{id}` | ● | ● | ○ | – | Engineers: only issues assigned to them |
| PATCH | `/api/quality-issues/{id}/status` | ● | ● | ○ | – | Engineers: only assigned issues; workflow enforced |
| PATCH | `/api/quality-issues/{id}/assign` | ● | ● | – | – | `assignedEngineerId: null` un-assigns |
| GET / POST | `/api/users` | ● | – | – | – | Search / role / `isActive` filters on GET |
| GET / PUT | `/api/users/{id}` | ● | – | – | – | |
| PATCH | `/api/users/{id}/status` | ● | – | – | – | An admin cannot deactivate their own account |

Records a caller may not see return **404** (not 403) so ids cannot be probed.

## Auth

### `POST /api/auth/register`

```json
{
  "fullName": "Jane Doe",
  "email": "jane@example.com",
  "password": "Passw0rdOK",
  "confirmPassword": "Passw0rdOK",
  "role": "QUALITY_ENGINEER",
  "verificationCode": "34567"
}
```

→ `201` `User`. `role` may be `QUALITY_ENGINEER`, or `SUPPLIER_USER` with `supplierId` of an **active**
supplier. `QUALITY_MANAGER` is accepted only when `ALLOW_PUBLIC_MANAGER_REGISTRATION=true`; otherwise `403`.
`ADMIN` is always `403`. The verification code is the server setting `PROTOTYPE_VERIFICATION_CODE`
(development default `34567`). A wrong code is `422` and the expected value is not returned by any endpoint.
Disabled entirely (`403`) when `ALLOW_PUBLIC_REGISTRATION=false`. Duplicate e-mail → `409`.

`GET /api/auth/registration-options` lists the roles and active suppliers the form may offer.

Passwords: 8+ characters, at most 72 bytes, at least one letter and one digit. `confirmPassword` must match.

### `POST /api/auth/login`

```json
{ "email": "jane@example.com", "password": "Passw0rdOK" }
```

→ `200`

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": { "id": 2, "fullName": "…", "email": "…", "role": "QUALITY_MANAGER", "isActive": true, "…": "…" }
}
```

The three token fields are snake_case because OAuth2 clients (and Swagger) expect those names.
Wrong e-mail or password → `401` with the same message for both; deactivated account → `403`.

### `GET /api/auth/me` → `User`

```json
{
  "id": 6, "fullName": "Suresh Varma", "email": "suresh.varma@abcmfg.example", "role": "SUPPLIER_USER",
  "companyName": "ABC Manufacturing", "phone": "…", "isActive": true,
  "supplierId": 1, "supplierName": "ABC Manufacturing",
  "createdAt": "…", "updatedAt": "…", "lastLogin": "…"
}
```

The password hash is never returned.

## Dashboard — `GET /api/dashboard`

All counters are computed from PostgreSQL on every request.

```json
{
  "stats": {
    "totalSuppliers": 8, "activeSuppliers": 6,
    "openIssues": 3, "underReview": 3, "criticalIssues": 3, "closedIssues": 2, "pendingActions": 4
  },
  "recentIssues": [ /* newest 3 QualityIssue */ ]
}
```

`criticalIssues` = `CRITICAL` severity and not `CLOSED`/`REJECTED`; `pendingActions` = status `CONTAINMENT`,
`CORRECTIVE_ACTION` or `VERIFICATION`.

## Suppliers

`GET /api/suppliers?search=&status=` → `Supplier[]` (`search` matches name, code, company, location;
`status` is `ACTIVE` | `INACTIVE` | `SUSPENDED`).

```json
{
  "id": 1, "supplierCode": "SUP-001", "name": "ABC Manufacturing", "companyName": "…",
  "contactPerson": "…", "email": "…", "phone": "…", "address": "…", "city": "Kochi", "state": "Kerala",
  "country": "India", "location": "Kochi, Kerala", "qualityRating": 92, "status": "ACTIVE",
  "createdAt": "…", "updatedAt": "…", "totalIssues": 3, "openIssues": 3, "closedIssues": 0
}
```

`GET /api/suppliers/{id}` adds `recentIssues: QualityIssue[]`.

`POST` body: `name` (required) plus optional `supplierCode` (auto-generated as `SUP-NNN` when omitted),
`companyName`, `contactPerson`, `email`, `phone`, `address`, `city`, `state`, `country`,
`qualityRating` (0–100) and `status`. `PUT` takes any subset of the same fields (status has its own endpoint).
A duplicate `supplierCode` → `409`. Suppliers are never deleted — set `status` to `INACTIVE` instead.
`PATCH …/status` body: `{ "status": "SUSPENDED" }`.

## Quality issues

`GET /api/quality-issues` query parameters:

| Parameter | Default | Description |
| --- | --- | --- |
| `page` | `1` | 1-based |
| `limit` | `20` | 1–100 |
| `status` | | One of the 7 statuses |
| `severity` | | `LOW` `MEDIUM` `HIGH` `CRITICAL` |
| `supplierId` | | Ignored for supplier users (always their own) |
| `assignedEngineerId` | | |
| `search` | | Issue number, title, part, defect type or supplier name |

→ `{ "items": QualityIssue[], "total": 13, "page": 1, "limit": 20, "pages": 1 }`, newest first.

`QualityIssue`:

```json
{
  "id": 1, "issueNumber": "QIR-2026-001", "supplierId": 1, "supplierName": "ABC Manufacturing",
  "title": "…", "description": "…", "partNumber": "…", "partName": "…", "drawingNumber": "…",
  "material": "…", "defectType": "…", "quantityInspected": 500, "quantityAffected": 23,
  "severity": "HIGH", "status": "OPEN", "reportedDate": "2026-09-02", "dueDate": "2026-09-30",
  "assignedEngineerId": 3, "assignedEngineerName": "Priya Nair",
  "createdById": 2, "createdByName": "…", "updatedById": null, "updatedByName": null,
  "createdAt": "…", "updatedAt": "…"
}
```

`GET /api/quality-issues/{id}` adds what the **current user** may do, so clients need not re-derive the rules:

```json
{ "…": "…", "allowedStatuses": ["UNDER_REVIEW", "REJECTED"],
  "permissions": { "canEdit": true, "canChangeStatus": true, "canAssign": false } }
```

`POST` body: required `supplierId`, `title`, `description`, `partNumber`, `partName`, `defectType`; optional
`severity` (default `MEDIUM`), `drawingNumber`, `material`, `quantityInspected`, `quantityAffected`
(≤ inspected), `reportedDate` (default today), `dueDate` (≥ reported), `assignedEngineerId`
(managers/admins only; an engineer's own issue is assigned to themself). New issues start as `OPEN` and get
the next `QIR-<year>-NNN` number. The supplier cannot be changed afterwards.

`PUT` takes any subset of the descriptive fields. `PATCH …/status` body `{ "status": "UNDER_REVIEW" }`.
`PATCH …/assign` body `{ "assignedEngineerId": 3 }` (the target must be an active engineer;
`null` un-assigns). `GET …/assignees` → `[{ "id", "fullName", "role" }]`.

### Status workflow

| From | May move to |
| --- | --- |
| `OPEN` | `UNDER_REVIEW`, `REJECTED` |
| `UNDER_REVIEW` | `CONTAINMENT`, `CORRECTIVE_ACTION`, `REJECTED`, `OPEN` |
| `CONTAINMENT` | `CORRECTIVE_ACTION`, `UNDER_REVIEW` |
| `CORRECTIVE_ACTION` | `VERIFICATION`, `CONTAINMENT` |
| `VERIFICATION` | `CLOSED`, `CORRECTIVE_ACTION` |
| `CLOSED`, `REJECTED` | `OPEN` (re-open) |

Anything else → `409` `Cannot change status from X to Y. Allowed: …`.

## Users (admin only)

`GET /api/users?search=&role=&isActive=` → `User[]`.
`POST` body: `fullName`, `email`, `password`, `role` (required); `companyName`, `phone`, `isActive`
(default `true`); `supplierId` — **required for `SUPPLIER_USER` and forbidden for every other role**.
`PUT` takes any subset (a `password` here resets it). `PATCH …/status` body `{ "isActive": false }`.
An admin cannot deactivate their own account or change their own role (`400`), which prevents locking everyone out.

## Errors

Every error is JSON with a `detail` message the app can show directly:

```json
{ "detail": "Incorrect email or password." }
```

Validation errors (`422`) also list each field, named as the client sent it (camelCase):

```json
{ "detail": "email: <message for the first problem>",
  "errors": [ { "field": "email", "message": "<message>" }, { "field": "password", "message": "<message>" } ] }
```

| Status | Meaning |
| --- | --- |
| 400 | Bad request (e.g. assignee is not an active engineer; admin changing their own role) |
| 401 | Missing, invalid or expired token; wrong credentials; deactivated user's token |
| 403 | Authenticated but not allowed (role, deactivated account, privileged self-registration) |
| 404 | Not found **or not visible to you** |
| 409 | Duplicate (e-mail, supplier code) or invalid status transition; also the safety net for rare write races |
| 422 | Validation failed |
| 503 | Database unavailable |
| 500 | Unexpected error — generic message; the traceback is only in the server log |

## `GET /api/health`

```json
{ "status": "ok", "service": "Supplier Quality AI API", "version": "0.3.0", "database": "connected" }
```

If PostgreSQL cannot be reached the response is still `200` with `"status": "degraded", "database": "disconnected"`.
