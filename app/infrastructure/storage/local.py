"""Where uploaded files are kept."""

import re
import shutil
import uuid
from pathlib import Path
from typing import BinaryIO

from app.domain.interfaces.file_storage import IFileStorage

# Keys are always built from database IDs, never from user-supplied names.
_KEY = re.compile(r"^[0-9a-f-]{36}/[0-9a-f-]{36}$")


class LocalFileStorage(IFileStorage):
    """Files on local disk, one folder per user. Another backend (e.g. S3)
    only needs these same methods."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    @staticmethod
    def new_key(user_id: uuid.UUID) -> str:
        return f"{user_id}/{uuid.uuid4()}"

    def path(self, key: str) -> Path:
        if not _KEY.match(key):
            raise ValueError("Invalid storage key.")
        return self.root / key

    def save(self, key: str, source: BinaryIO) -> None:
        """Copy `source` in. The file appears under its key only when complete."""
        target = self.path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(".part")
        try:
            with partial.open("wb") as out:
                shutil.copyfileobj(source, out, 1024 * 1024)
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)

    def delete_user(self, user_id: uuid.UUID) -> None:
        shutil.rmtree(self.root / str(user_id), ignore_errors=True)
