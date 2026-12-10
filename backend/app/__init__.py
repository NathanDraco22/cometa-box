"""Application package.

The FastAPI Onion template imports its modules as top-level packages
(``api``, ``core``, ``repos``, ``services``, ``tools``) and configures
``pythonpath = ["app"]`` for pytest.

This module keeps both import styles working: ``import main`` (template style)
and ``from app.main import app`` (required for the project entry point).
"""

import sys
from pathlib import Path

_APP_DIR = str(Path(__file__).resolve().parent)

if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)
