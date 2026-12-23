# Database

PostgreSQL database `supplier_quality_ai`.

| Item | Purpose |
| --- | --- |
| `setup.sh` | Creates the **empty** database if it does not exist (idempotent). |
| `../backend/alembic/` | **The schema.** Alembic migrations create and evolve every table. |
| `../backend/app/seed.py` | Optional development sample data (`python -m app.seed`). |

There is deliberately no hand-written `schema.sql` any more: a second copy of the schema would drift from
the migrations. Read `backend/alembic/versions/` (or run `pg_dump --schema-only`) to see the real DDL.

## Setup

```bash
# macOS (Homebrew)
brew install postgresql@17
brew services start postgresql@17

./database/setup.sh                       # create the empty database
cd backend && alembic upgrade head        # create the tables
python -m app.seed                        # optional: development sample data
```

`setup.sh` uses the standard libpq variables, so nothing is hard-coded:

```bash
PGHOST=localhost PGPORT=5432 PGUSER=postgres PGPASSWORD=... ./database/setup.sh
DB_NAME=my_other_db ./database/setup.sh        # use another database name
```

## Connecting the backend

Put the connection string in `backend/.env` (never commit it):

```
# Homebrew default: trust auth as your OS user, no password
DATABASE_URL=postgresql://your_os_user@localhost:5432/supplier_quality_ai

# A dedicated role with a password
DATABASE_URL=postgresql://sqai_user:change_me@localhost:5432/supplier_quality_ai
```

To create a dedicated role instead of using your own user:

```sql
CREATE ROLE sqai_user LOGIN PASSWORD 'change_me';
GRANT ALL PRIVILEGES ON DATABASE supplier_quality_ai TO sqai_user;
\c supplier_quality_ai
GRANT ALL ON SCHEMA public TO sqai_user;
```

## Tables (Phase 2)

| Table | Notes |
| --- | --- |
| `users` | `email` unique, `password_hash` (bcrypt), `role` (`ADMIN` / `QUALITY_MANAGER` / `QUALITY_ENGINEER` / `SUPPLIER_USER`), `is_active`, `last_login`, nullable `supplier_id` (supplier users only). |
| `suppliers` | `supplier_code` unique, `quality_rating` 0–100 (nullable), `status` (`ACTIVE` / `INACTIVE` / `SUSPENDED`). Suppliers are deactivated, never deleted. |
| `quality_issues` | `issue_number` unique (`QIR-<year>-NNN` from sequence `issue_number_seq`), `severity`, `status` (workflow), `assigned_engineer_id`, `created_by_id`, `updated_by_id`. |
| `phase1_*` | Only present if the database held Phase 1 data when migration `0001` ran; kept as a safe archive. Drop them yourself once you no longer need them. |

Roles and statuses are stored as plain strings validated by the application (not PostgreSQL enums), so
adding a value later is a code change, not a risky `ALTER TYPE`.

## Migrations

```bash
cd backend
alembic upgrade head          # apply
alembic current               # what is applied
alembic downgrade -1          # undo the last migration
alembic revision --autogenerate -m "add column x"   # then READ the generated file
```

Rules this project follows: migrations are reviewed before they are committed, nothing is dropped
automatically, and the application never calls `create_all` at runtime.

## Resetting a development database

```bash
cd backend
python -m app.reset_demo_users --confirm   # deletes only the old demo login accounts
```

Suppliers, quality issues and documents stay. The command refuses to run when `ENVIRONMENT=production`.
`python -m app.seed --reset` no longer wipes tables. To start from nothing:
`dropdb supplier_quality_ai && ./database/setup.sh && (cd backend && alembic upgrade head)`.
