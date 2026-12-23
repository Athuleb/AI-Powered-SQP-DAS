"""Load DEVELOPMENT sample suppliers and quality issues.

    python -m app.seed

Does not create user accounts. Quality issues are added only when the database
has no issues yet and an internal user (admin, manager or engineer) already
exists to record as the creator. Run `alembic upgrade head` first.

The command refuses to run when ENVIRONMENT=production, and it refuses `--reset`
so it cannot wipe suppliers, issues or documents. Demo login accounts are removed
with `python -m app.reset_demo_users --confirm`.
"""

import argparse
import sys

from app.database.connection import SessionLocal
from app.services.seed import SeedError, seed_demo_data


def main() -> int:
    parser = argparse.ArgumentParser(description="Load development sample suppliers and issues.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="rejected: this command no longer deletes rows",
    )
    args = parser.parse_args()

    try:
        with SessionLocal() as db:
            counts = seed_demo_data(db, reset=args.reset)
    except SeedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    pending = counts.pop("issues_pending_user", 0)
    print("Sample data: " + ", ".join(f"{n} {name.replace('_', ' ')}" for name, n in counts.items()))
    print("Demo user accounts are not created by this command.")
    if pending:
        print("Quality issues were not created because no internal user exists yet.")
        print("Create an administrator with `python -m app.bootstrap_admin`, then run this command again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
