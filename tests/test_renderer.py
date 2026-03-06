"""
Tests for dashboard_describer.renderer.render_guide().

Uses simple dataclass stubs for AI response types so tests don't depend on ai_client.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import pytest

from dashboard_describer.models import (
    DashboardModel,
    PanelModel,
    QueryModel,
    RowModel,
    VariableModel,
)
from dashboard_describer.renderer import render_guide


# ---------------------------------------------------------------------------
# Stub AI types (mirror dashboard_describer.ai_client interfaces)
# ---------------------------------------------------------------------------


@dataclass
class PanelDescription:
    panel_id: int
    what_it_shows: str
    when_to_worry: str
    thresholds_explained: Optional[str] = None


@dataclass
class RowDescriptions:
    panel_descriptions: List[PanelDescription]
    how_panels_relate: str


@dataclass
class DashboardOverview:
    purpose: str
    variable_purposes: Dict[str, str] = field(default_factory=dict)


@dataclass
class QuickReference:
    checklist: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_dashboard():
    panel = PanelModel(
        id=1,
        title="CPU Panel",
        type="timeseries",
        queries=[QueryModel(ref_id="A", expr="rate(cpu_usage[5m])")],
    )
    row = RowModel(title="CPU & Memory", panels=[panel])
    var = VariableModel(name="namespace", type="query", query="label_values(namespace)")
    return DashboardModel(
        title="Test Dashboard",
        time_from="now-1h",
        time_to="now",
        refresh="30s",
        variables=[var],
        rows=[row],
    )


@pytest.fixture
def sample_overview():
    return DashboardOverview(
        purpose="Monitors cluster resource usage",
        variable_purposes={"namespace": "Filter by namespace"},
    )


@pytest.fixture
def sample_row_results():
    desc = PanelDescription(
        panel_id=1,
        what_it_shows="CPU usage",
        when_to_worry="When above 90%",
        thresholds_explained="Red at 90%",
    )
    row_desc = RowDescriptions(
        panel_descriptions=[desc],
        how_panels_relate="CPU and memory move together under load",
    )
    return {"CPU & Memory": row_desc}


@pytest.fixture
def sample_quick_ref():
    return QuickReference(checklist=["Check CPU first", "Then check memory"])


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_render_header(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref):
    output = render_guide(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref)
    assert "Test Dashboard" in output
    assert "# Test Dashboard" in output


def test_render_variables(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref):
    output = render_guide(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref)
    assert "namespace" in output
    assert "Filter by namespace" in output


def test_render_panels_by_row(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref):
    output = render_guide(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref)
    assert "CPU & Memory" in output
    assert "CPU usage" in output


def test_render_how_panels_relate(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref):
    output = render_guide(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref)
    assert "How Panels Relate" in output


def test_render_quick_reference(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref):
    output = render_guide(sample_dashboard, sample_overview, sample_row_results, sample_quick_ref)
    assert "Quick Reference" in output
    assert "Check CPU first" in output
