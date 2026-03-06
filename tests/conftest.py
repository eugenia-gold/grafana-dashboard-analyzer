import json
import pytest
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text())


@pytest.fixture
def modern_dashboard() -> dict:
    return _load("modern_dashboard.json")


@pytest.fixture
def legacy_dashboard() -> dict:
    return _load("legacy_dashboard.json")


@pytest.fixture
def collapsed_rows_dashboard() -> dict:
    return _load("collapsed_rows_dashboard.json")


@pytest.fixture
def wrapper_dashboard() -> dict:
    return _load("wrapper_dashboard.json")


@pytest.fixture
def missing_fields_dashboard() -> dict:
    return _load("missing_fields_dashboard.json")
