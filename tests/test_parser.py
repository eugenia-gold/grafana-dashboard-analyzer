"""
Tests for parser.py: parse_dashboard() function.
All tests import from dashboard_describer.parser and dashboard_describer.models.
Tests will fail (ImportError) until Plan 02 and Plan 03 are complete — this is expected.
"""
import pytest
from dashboard_describer.parser import parse_dashboard
from dashboard_describer.models import DashboardModel, PanelModel


def test_parse_modern_format(modern_dashboard):
    """PARSE-01: Modern flat panels[] format produces a DashboardModel with panels."""
    result = parse_dashboard(modern_dashboard)
    assert isinstance(result, DashboardModel)
    total_panels = sum(len(row.panels) for row in result.rows)
    assert total_panels > 0


def test_parse_legacy_format(legacy_dashboard):
    """PARSE-02: Legacy rows[].panels[] format produces a DashboardModel with panels."""
    result = parse_dashboard(legacy_dashboard)
    assert isinstance(result, DashboardModel)
    total_panels = sum(len(row.panels) for row in result.rows)
    assert total_panels > 0


def test_collapsed_row_panels_not_dropped(collapsed_rows_dashboard):
    """PARSE-03: Panels inside collapsed rows appear in parser output."""
    result = parse_dashboard(collapsed_rows_dashboard)
    all_panels = [p for row in result.rows for p in row.panels]
    # Fixture has 1 panel in open row + 1 panel in collapsed row = 2 panels total
    assert len(all_panels) == 2
    titles = {p.title for p in all_panels}
    assert "Panel in Open Row" in titles
    assert "Panel Inside Collapsed Row" in titles


def test_dashboard_metadata(modern_dashboard):
    """PARSE-04: Dashboard title, tags, and refresh are extracted."""
    result = parse_dashboard(modern_dashboard)
    assert result.title == "Test Dashboard"
    assert "kubernetes" in result.tags
    assert result.refresh == "30s"


def test_template_variables(modern_dashboard):
    """PARSE-05: Template variables are extracted with name and type."""
    result = parse_dashboard(modern_dashboard)
    assert len(result.variables) == 1
    var = result.variables[0]
    assert var.name == "namespace"
    assert var.type == "query"


def test_panel_fields(modern_dashboard):
    """PARSE-06: Panel title, type, description, and grid_pos are extracted."""
    result = parse_dashboard(modern_dashboard)
    # First panel in first row is CPU Usage (timeseries)
    panel = result.rows[0].panels[0]
    assert panel.title == "CPU Usage"
    assert panel.type == "timeseries"
    assert panel.description == "Pod CPU usage over time"
    assert panel.grid_pos.w == 12


def test_panel_queries(modern_dashboard):
    """PARSE-07: Panel queries include expr and legend_format."""
    result = parse_dashboard(modern_dashboard)
    panel = result.rows[0].panels[0]
    assert len(panel.queries) == 1
    assert "container_cpu_usage_seconds_total" in panel.queries[0].expr
    assert panel.queries[0].legend_format == "{{pod}}"


def test_panel_field_config(modern_dashboard):
    """PARSE-08: Thresholds, unit, min, max are extracted from fieldConfig."""
    result = parse_dashboard(modern_dashboard)
    panel = result.rows[0].panels[0]
    assert panel.unit == "percentunit"
    assert panel.min == 0
    assert panel.max == 1
    assert panel.thresholds is not None
    # Base step has value None (negative infinity)
    assert panel.thresholds.steps[0].value is None
    assert panel.thresholds.steps[1].value == 0.7


def test_datasource_normalization(modern_dashboard):
    """PARSE-09: Datasource is normalized to string regardless of format."""
    result = parse_dashboard(modern_dashboard)
    # Panel 0: datasource is string "Prometheus"
    assert result.rows[0].panels[0].datasource == "Prometheus"
    # Panel 1 in fixture has datasource as object {"type": "prometheus", "uid": "abc123"}
    # After normalization it should be the uid string "abc123"
    # Find the stat panel (Pod Count)
    all_panels = [p for row in result.rows for p in row.panels]
    stat_panel = next(p for p in all_panels if p.title == "Pod Count")
    assert stat_panel.datasource == "abc123"


def test_missing_optional_fields(missing_fields_dashboard):
    """PARSE-10: Missing optional fields do not crash the parser; queries defaults to []."""
    result = parse_dashboard(missing_fields_dashboard)
    assert isinstance(result, DashboardModel)
    all_panels = [p for row in result.rows for p in row.panels]
    no_targets = next(p for p in all_panels if p.title == "No Targets Panel")
    assert no_targets.queries == []
    no_thresholds = next(p for p in all_panels if p.title == "No Thresholds Panel")
    assert no_thresholds.thresholds is None


def test_row_and_text_panel_skipped(modern_dashboard):
    """PARSE-11: type='row' panels are not in any panel list; type='text' panels are dropped."""
    result = parse_dashboard(modern_dashboard)
    all_panels = [p for row in result.rows for p in row.panels]
    types = {p.type for p in all_panels}
    assert "row" not in types
    assert "text" not in types


def test_unsupported_panel_type(modern_dashboard):
    """PARSE-12: Unsupported panel types get is_supported=False and a message."""
    result = parse_dashboard(modern_dashboard)
    all_panels = [p for row in result.rows for p in row.panels]
    # modern_dashboard.json contains a piechart panel which is not in the allowlist
    piechart = next((p for p in all_panels if p.title == "Namespace Distribution"), None)
    assert piechart is not None
    assert piechart.is_supported is False
    assert "piechart" in piechart.unsupported_message.lower()
