"""Delete accounts created by the frontend's end-to-end tests.

Only addresses matching e2e-%@example.com are removed (their sessions,
messages, documents and usage cascade), along with their uploaded files. Run from the repository root:

    python scripts/e2e_cleanup.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine, text  # noqa: E402

from app.core.Config import get_settings  # noqa: E402
from app.infrastructure.storage.local import LocalFileStorage  # noqa: E402

PATTERN = "e2e-%@example.com"


def main() -> None:
    engine = create_engine(get_settings().database_url)
    with engine.begin() as conn:
        deleted = conn.scalars(text("DELETE FROM users WHERE email LIKE :p RETURNING id"), {"p": PATTERN}).all()
    storage = LocalFileStorage(get_settings().storage_dir)
    for user_id in deleted:
        storage.delete_user(user_id)
    print(f"e2e cleanup: removed {len(deleted)} test account(s)")


if __name__ == "__main__":
    main()
