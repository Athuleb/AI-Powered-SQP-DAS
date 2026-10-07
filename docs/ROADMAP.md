# Roadmap

The phase numbers below match the "coming in Phase N" messages shown in the app.

| Phase | Theme | Status |
| --- | --- | --- |
| 1 | Project setup & mobile UI | **Done** |
| 2 | Authentication & core management | **Done** (current) |
| 3 | Documents: upload, storage and text extraction | Planned |
| 4 | AI analysis | Planned |
| 5 | Report generation (SCAR / 8D / FAIR) and approvals | Planned |

## Phase 1 — Setup & mobile UI

Delivered: monorepo structure, FastAPI service with PostgreSQL, read-only endpoints, health check and Swagger,
the complete mobile UI with mock data, centralised Axios client, Backend Status indicator, loading / empty /
error handling, design system.

## Phase 2 — Authentication & core management (current)

Delivered:

- JWT login and registration (no privileged self-registration), bcrypt hashing, `GET /api/auth/me`
- Role-based access control enforced on the backend: Admin, Quality Manager, Quality Engineer, Supplier User
- Tables `users`, `suppliers`, `quality_issues` via Alembic (`0001`, non-destructive for Phase 1 data)
- Admin user management; supplier and quality-issue CRUD with status workflow and engineer assignment
- Database-computed dashboard; server-side search, filtering and pagination
- Development seed data, 127 pytest tests, Swagger with Bearer auth
- Mobile: real login, `expo-secure-store`, session restore, 401 handling, role-aware screens, forms,
  User Management, pull-to-refresh and loading / empty / error states

Still mock on purpose: Documents, Notifications and the AI / report / corrective-action workspaces.

Deliberately **not** included: AI/LLM, RAG, embeddings, pgvector, OCR, PDF/Excel extraction, NLP/ML,
AI-generated reports, Celery, Redis, cloud deployment.

Carried forward as known gaps (candidates for a hardening pass before production): login rate limiting and
lockout, refresh tokens / token revocation, password reset and change-password, UUID identifiers, a date picker,
on-device (emulator / physical) test automation, and removal of the shared development password.

## Phase 3 — Documents

- Upload from camera and file picker, file storage, metadata in PostgreSQL
- Download / preview, links between documents and issues
- Text extraction from PDF, Excel and Word

## Phase 4 — AI analysis

- Analyse issue details and uploaded documents (root-cause suggestions, similar past issues)
- Retrieval over stored documents
- Human-review UX so engineers can accept, edit or reject AI output

## Phase 5 — Report generation

- Draft SCAR, 8D and FAIR reports from analysed data
- Edit, review, approve, export (PDF) and send to suppliers
- Audit trail of changes and approvals
