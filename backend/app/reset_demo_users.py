"""Delete development demo login accounts. Keeps suppliers, issues and documents.

    python -m app.reset_demo_users --confirm

Refuses to run when ENVIRONMENT=production. Without --confirm it makes no changes.
The accounts removed are the former seed emails (admin@orionauto.example and the
other six). Any other user, including an administrator you created yourself, is
left in place. After this command, create the first administrator with
`python -m app.bootstrap_admin` if none remains.
"""

import argparse
import sys

from app.database.connection import SessionLocal
from app.services.demo_users import DemoUserResetError, reset_demo_users


def main() -> int:
    parser = argparse.ArgumentParser(description="Delete development demo user accounts.")
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="required: delete the known development demo user accounts",
    )
    args = parser.parse_args()
    if not args.confirm:
        print("error: pass --confirm to delete development demo user accounts.", file=sys.stderr)
        print("No changes were made.", file=sys.stderr)
        return 1

    try:
        with SessionLocal() as db:
            result = reset_demo_users(db, confirm=True)
    except DemoUserResetError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    deleted = result["deleted_emails"]
    if deleted:
        print(f"Deleted {len(deleted)} development demo account(s):")
        for email in deleted:
            print(f"  {email}")
    else:
        print("No development demo accounts were found. Nothing was deleted.")
    print(f"Quality issues kept (user links cleared on {result['issues_detached']}).")
    print(f"Documents kept (uploader links cleared on {result['documents_detached']}).")
    print("Suppliers were not modified.")

    preserved = result["preserved_admin_emails"]
    if preserved:
        print("Preserved administrator accounts:")
        for email in preserved:
            print(f"  {email}")
    else:
        print("No administrator account remains.")
        print("Create the first one with `python -m app.bootstrap_admin` (development only).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
