"""Load DEVELOPMENT sample data.

    python -m app.seed            # only when the database has no users yet
    python -m app.seed --reset    # wipe users/suppliers/quality_issues first (development only)

Run `alembic upgrade head` first. All demo accounts share the password from
SEED_USER_PASSWORD (default "ChangeMe@123"), which MUST be changed or the demo
accounts removed before the system is used for anything real.
"""

import argparse
import sys

from app.core.config import settings
from app.database.connection import SessionLocal
from app.services.seed import USERS, SeedError, seed_demo_data


def main() -> int:
    parser = argparse.ArgumentParser(description="Load development sample data.")
    parser.add_argument("--reset", action="store_true", help="delete existing core data first")
    args = parser.parse_args()

    try:
        with SessionLocal() as db:
            counts = seed_demo_data(db, reset=args.reset)
    except SeedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print("Demo data loaded: " + ", ".join(f"{n} {name.replace('_', ' ')}" for name, n in counts.items()))
    print("\nDEVELOPMENT accounts (all use the password in SEED_USER_PASSWORD):")
    for email, full_name, role, *_ in USERS:
        print(f"  {role.value:<17} {email:<40} {full_name}")
    if settings.SEED_USER_PASSWORD == "ChangeMe@123":
        print("\nWARNING: the default demo password is in use. Set SEED_USER_PASSWORD in .env,")
        print("and never use these accounts outside development.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
