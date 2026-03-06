import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock
from dashboard_describer.models import (
    DashboardModel, RowModel, PanelModel, QueryModel,
    Thresholds, ThresholdStep, VariableModel,
)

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


@pytest.fixture
def simple_panel():
    return PanelModel(
        id=1, title="CPU Usage", type="timeseries",
        queries=[QueryModel(ref_id="A", expr='rate(cpu_usage_total[5m])', legend_format="{{pod}}")],
        thresholds=Thresholds(mode="absolute", steps=[
            ThresholdStep(color="green", value=None),
            ThresholdStep(color="red", value=80.0),
        ]),
        unit="percent",
    )


@pytest.fixture
def simple_dashboard(simple_panel):
    row1 = RowModel(title="CPU & Memory", panels=[simple_panel])
    panel2 = PanelModel(id=2, title="Network In", type="timeseries",
                        queries=[QueryModel(ref_id="A", expr='rate(net_receive_bytes[5m])')])
    row2 = RowModel(title="Network", panels=[panel2])
    return DashboardModel(
        title="Test Dashboard",
        description="K8s overview",
        tags=["kubernetes"],
        time_from="now-1h",
        time_to="now",
        refresh="30s",
        variables=[VariableModel(name="namespace", type="query", query="label_values(kube_pod_info, namespace)")],
        rows=[row1, row2],
    )


@pytest.fixture
def mock_ai_client():
    """Returns a MagicMock that mimics AIClient interface."""
    client = MagicMock()
    client.call_count = 0
    return client
