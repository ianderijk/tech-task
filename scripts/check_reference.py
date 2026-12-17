"""Run test_app.py against a reference solution instead of the candidate's code.

Swaps in scripts/reference/app_<variant>.py for tech_task.app and points
Database at scripts/reference/queries instead of src/tech_task/queries.

Usage: uv run python scripts/check_reference.py [polars|pandas]
"""

import importlib
import sys
from pathlib import Path

import pytest

from tech_task import helpers

REFERENCE_DIR = Path(__file__).parent / "reference"

sys.path.insert(0, str(REFERENCE_DIR))
variant = sys.argv[1] if len(sys.argv) > 1 else "polars"
sys.modules["tech_task.app"] = importlib.import_module(f"app_{variant}")
helpers.QUERIES_DIR = REFERENCE_DIR / "queries"
sys.exit(pytest.main(["-q", "-p", "no:cacheprovider"]))
