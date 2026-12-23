"""Create the first administrator. Development only. Not a public API.

    python -m app.bootstrap_admin \\
        --email you@college.example \\
        --full-name "Your Name" \\
        --password "a password with letters and a number" \\
        --secret "$INITIAL_ADMIN_SECRET"

Set INITIAL_ADMIN_SECRET in backend/.env first (for example `openssl rand -hex 16`).
The command refuses to run when ENVIRONMENT=production, when the secret does not
match, or when any administrator already exists. Replace the prototype
verification code before any real deployment; this command does not use it.
"""

import argparse
import sys

from app.database.connection import SessionLocal
from app.services.bootstrap_admin import BootstrapError, create_initial_admin


def main() -> int:
    parser = argparse.ArgumentParser(description="Create the first development administrator.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--full-name", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--secret", required=True, help="must match INITIAL_ADMIN_SECRET")
    args = parser.parse_args()

    try:
        with SessionLocal() as db:
            user = create_initial_admin(
                db,
                email=args.email,
                full_name=args.full_name,
                password=args.password,
                secret=args.secret,
            )
    except BootstrapError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Created administrator {user.email} (id {user.id}).")
    print("Sign in with that email and the password you just chose.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
