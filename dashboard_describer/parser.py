"""
Parser for Grafana dashboard JSON.

Public API: parse_dashboard(data: dict) -> DashboardModel
"""
from __future__ import annotations

from typing import List, Optional

from dashboard_describer.models import (
    DashboardModel,
    GridPos,
    PanelModel,
    QueryModel,
    RowModel,
    Thresholds,
    ThresholdStep,
    VariableModel,
)

SUPPORTED_PANEL_TYPES = frozenset({
    "timeseries", "stat", "gauge", "table",
    "barchart", "heatmap", "graph",
})


def parse_dashboard(data: dict) -> DashboardModel:
    """Parse a Grafana dashboard JSON dict into a DashboardModel."""
    # Auto-unwrap wrapper format
    if "dashboard" in data:
        data = data["dashboard"]

    # Format detection: prefer legacy rows[] if present (non-empty or no panels key)
    raw_rows = data.get("rows")
    if raw_rows is not None and (raw_rows or "panels" not in data):
        rows = _parse_panels_legacy(raw_rows)
    else:
        rows = _parse_panels_modern(data.get("panels", []))

    time = data.get("time", {}) or {}

    return DashboardModel(
        title=data.get("title", ""),
        description=data.get("description"),
        tags=data.get("tags", []),
        time_from=time.get("from"),
        time_to=time.get("to"),
        refresh=data.get("refresh"),
        variables=_parse_variables(data.get("templating", {}).get("list", [])),
        rows=rows,
    )


def _parse_panels_modern(raw_panels: list) -> List[RowModel]:
    """Parse flat panels[] list (modern Grafana format) into RowModels."""
    current_row_title = "Default"
    current_row_panels: List[PanelModel] = []
    rows: List[RowModel] = []

    for p in raw_panels:
        panel_type = p.get("type")
        if panel_type == "row":
            # Flush current accumulation only if there's something to flush
            if rows or current_row_panels:
                rows.append(RowModel(title=current_row_title, panels=current_row_panels))
            current_row_title = p.get("title") or "Unnamed Row"
            current_row_panels = []
            # Extract panels collapsed inside the row marker
            for nested in p.get("panels", []):
                parsed = _parse_panel(nested)
                if parsed is not None:
                    current_row_panels.append(parsed)
        elif panel_type == "text":
            continue
        else:
            parsed = _parse_panel(p)
            if parsed is not None:
                current_row_panels.append(parsed)

    # Always append final row (preserves structure even if empty)
    rows.append(RowModel(title=current_row_title, panels=current_row_panels))
    return rows


def _parse_panels_legacy(raw_rows: list) -> List[RowModel]:
    """Parse legacy rows[].panels[] format into RowModels."""
    result = []
    for r in raw_rows:
        title = r.get("title", "Default")
        panels = []
        for p in r.get("panels", []):
            parsed = _parse_panel(p)
            if parsed is not None:
                panels.append(parsed)
        result.append(RowModel(title=title, panels=panels))
    return result


def _parse_panel(p: dict) -> Optional[PanelModel]:
    """Parse a single panel dict into a PanelModel, or None if it should be skipped."""
    panel_type = p.get("type", "")
    if panel_type in ("row", "text"):
        return None

    field_defaults = p.get("fieldConfig", {}).get("defaults", {}) or {}
    thresholds_raw = field_defaults.get("thresholds")
    thresholds = _parse_thresholds(thresholds_raw) if thresholds_raw else None

    queries = [_parse_query(t) for t in p.get("targets", [])]

    is_supported = panel_type in SUPPORTED_PANEL_TYPES
    unsupported_message = (
        f"Panel type '{panel_type}' is not supported" if not is_supported else ""
    )

    grid_pos_raw = p.get("gridPos", {}) or {}
    grid_pos = GridPos(
        x=grid_pos_raw.get("x", 0),
        y=grid_pos_raw.get("y", 0),
        w=grid_pos_raw.get("w", 12),
        h=grid_pos_raw.get("h", 9),
    )

    return PanelModel(
        id=p.get("id"),
        title=p.get("title", ""),
        type=panel_type,
        description=p.get("description"),
        grid_pos=grid_pos,
        datasource=p.get("datasource"),
        queries=queries,
        unit=field_defaults.get("unit"),
        min=field_defaults.get("min"),
        max=field_defaults.get("max"),
        thresholds=thresholds,
        is_supported=is_supported,
        unsupported_message=unsupported_message,
    )


def _parse_query(t: dict) -> QueryModel:
    """Parse a single target dict into a QueryModel."""
    return QueryModel(
        ref_id=t.get("refId", "A"),
        expr=t.get("expr"),
        legend_format=t.get("legendFormat"),
        datasource=t.get("datasource"),
    )


def _parse_thresholds(raw: dict) -> Thresholds:
    """Parse a thresholds dict into a Thresholds model."""
    steps = [
        ThresholdStep(color=s.get("color", "green"), value=s.get("value"))
        for s in raw.get("steps", [])
    ]
    return Thresholds(mode=raw.get("mode", "absolute"), steps=steps)


def _parse_variables(raw_list: list) -> List[VariableModel]:
    """Parse templating list into VariableModel list."""
    result = []
    for v in raw_list:
        raw_query = v.get("query")
        # In modern Grafana, `query` may be a dict (e.g. {"query": "...", "qryType": 1})
        # Extract the inner "query" string, or fall back to str() for safety.
        if isinstance(raw_query, dict):
            raw_query = raw_query.get("query", "")
        elif raw_query is not None:
            raw_query = str(raw_query)
        result.append(VariableModel(
            name=v.get("name", ""),
            type=v.get("type", "query"),
            query=raw_query,
            datasource=v.get("datasource"),
        ))
    return result
