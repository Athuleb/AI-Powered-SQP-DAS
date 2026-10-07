#!/usr/bin/env bash
# Creates the empty `supplier_quality_ai` PostgreSQL database if it does not exist yet.
# Safe to run repeatedly. It does NOT create tables: the schema is owned by the
# Alembic migrations in backend/alembic (run `alembic upgrade head` afterwards).
#
# Connection settings come from the standard libpq variables, so nothing is
# hard-coded here:
#   PGHOST (default localhost), PGPORT (default 5432), PGUSER (default: your OS user),
#   PGPASSWORD (if your server requires one)
#
# Usage:
#   ./database/setup.sh              # create the database

set -euo pipefail

DB_NAME="${DB_NAME:-supplier_quality_ai}"
export PGHOST="${PGHOST:-localhost}"
export PGPORT="${PGPORT:-5432}"

if ! command -v psql >/dev/null 2>&1; then
  echo "error: psql not found. Install PostgreSQL first (see database/README.md)." >&2
  exit 1
fi

if ! psql -d postgres -qAt -c "SELECT 1" >/dev/null 2>&1; then
  echo "error: cannot connect to PostgreSQL at ${PGHOST}:${PGPORT}." >&2
  echo "       Is the server running? Are PGUSER / PGPASSWORD correct?" >&2
  exit 1
fi

exists="$(psql -d postgres -qAt -c "SELECT 1 FROM pg_database WHERE datname = '${DB_NAME}'")"
if [ "${exists}" = "1" ]; then
  echo "Database '${DB_NAME}' already exists."
else
  createdb "${DB_NAME}"
  echo "Created database '${DB_NAME}'."
fi

echo "Next: set DATABASE_URL and SECRET_KEY in backend/.env, then from backend/ run:"
echo "        alembic upgrade head && python -m app.seed"
