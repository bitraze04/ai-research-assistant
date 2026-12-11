"""Write the API's OpenAPI schema to a file, without starting a server or
touching the database. Used to generate the frontend's TypeScript types.

    python scripts/export_openapi.py frontend/openapi.json
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# The schema doesn't depend on secrets; supply a placeholder if none is set
# so this also works in CI without a real .env.
os.environ.setdefault("SECRET_KEY", "openapi-export-placeholder-secret-key-000000")

from app.main import app  # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "frontend" / "openapi.json")
out.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"Wrote {out}")
