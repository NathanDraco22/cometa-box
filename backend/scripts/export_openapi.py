"""Export the FastAPI OpenAPI contract to ``backend/openapi.json``."""

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT / "app"))

from main import app  # noqa: E402


def main() -> None:
    output_path = BACKEND_ROOT / "openapi.json"
    output_path.write_text(
        json.dumps(app.openapi(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"OpenAPI written to {output_path}")


if __name__ == "__main__":
    main()
