import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.database.session import SessionLocal  # noqa: E402
from app.services.bootstrap import bootstrap_super_admin  # noqa: E402


def main() -> None:
    with SessionLocal() as db:
        admin = bootstrap_super_admin(db)
        if admin:
            print(f"Super Admin ready: {admin.email} ({admin.id})")
        else:
            print("SUPER_ADMIN_PASSWORD not set; skipping bootstrap.")


if __name__ == "__main__":
    main()
