"""
Pure markdown renderer for Grafana dashboard guides.

render_guide() accepts a DashboardModel plus AI response objects and returns
a complete markdown string. No side effects, no API calls.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from dashboard_describer.models import DashboardModel

if TYPE_CHECKING:
    # Imported only for type annotations to avoid circular runtime imports
    from dashboard_describer.ai_client import (
        DashboardOverview,
        QuickReference,
        RowDescriptions,
    )


def _table_row(*cols: Any) -> str:
    """Return a markdown table row string."""
    return "| " + " | ".join(str(c) for c in cols) + " |"


def render_guide(
    dashboard: DashboardModel,
    overview: "DashboardOverview",
    row_results: "Dict[str, RowDescriptions]",
    quick_ref: "QuickReference",
) -> str:
    """
    Build and return a complete markdown guide string for a Grafana dashboard.

    Parameters
    ----------
    dashboard:   Parsed domain model of the Grafana dashboard.
    overview:    AI-generated dashboard overview (purpose, variable_purposes).
    row_results: AI-generated per-row descriptions, keyed by row.title.
    quick_ref:   AI-generated quick-reference checklist.

    Returns
    -------
    str  Markdown document, lines joined by '\\n'.
    """
    lines: list[str] = []

    # ------------------------------------------------------------------
    # 1. Header section (REND-01)
    # ------------------------------------------------------------------
    lines.append(f"# {dashboard.title}")
    lines.append("")
    lines.append(f"**Purpose:** {overview.purpose}")
    lines.append("")

    # Property table
    first_datasource = "Multiple"
    if dashboard.rows and dashboard.rows[0].panels:
        ds = dashboard.rows[0].panels[0].datasource
        if ds:
            first_datasource = ds

    lines.append("| Property | Value |")
    lines.append("|----------|-------|")
    lines.append(_table_row("Data Source", first_datasource))
    lines.append(_table_row("Refresh", dashboard.refresh or "Manual"))
    lines.append(_table_row(
        "Time Range",
        f"{dashboard.time_from or '-'} to {dashboard.time_to or '-'}",
    ))
    lines.append("")

    # ------------------------------------------------------------------
    # 2. Template Variables section (REND-02)
    # ------------------------------------------------------------------
    if dashboard.variables:
        lines.append("## Template Variables")
        lines.append("")
        lines.append("| Variable | Type | Query | Purpose |")
        lines.append("|----------|------|-------|---------|")
        for var in dashboard.variables:
            purpose = getattr(overview, "variable_purposes", {}).get(var.name, "-")
            lines.append(_table_row(
                var.name,
                var.type,
                var.query or "-",
                purpose,
            ))
        lines.append("")

    # ------------------------------------------------------------------
    # 3. Panels by row (REND-03 + REND-04)
    # ------------------------------------------------------------------
    for row in dashboard.rows:
        lines.append(f"## {row.title}")
        lines.append("")

        row_result = row_results.get(row.title)

        if row_result is not None:
            lines.append("### How Panels Relate")
            lines.append("")
            lines.append(row_result.how_panels_relate)
            lines.append("")

        # Build panel description lookup
        desc_map: dict[int, Any] = {}
        if row_result is not None:
            desc_map = {
                d.panel_id: d
                for d in (row_result.panel_descriptions or [])
            }

        for panel in row.panels:
            lines.append(f"### Panel {panel.id}: {panel.title}")
            lines.append(f"**Type:** {panel.type}")
            query_expr = panel.queries[0].expr if panel.queries else "-"
            lines.append(f"**Query:** `{query_expr}`")
            lines.append("")

            desc = desc_map.get(panel.id) if panel.id is not None else None

            lines.append(f"**What It Shows:** {desc.what_it_shows if desc else '-'}")
            lines.append("")
            lines.append(f"**When to Worry:** {desc.when_to_worry if desc else '-'}")
            lines.append("")

            if desc and getattr(desc, "thresholds_explained", None):
                lines.append(f"**Thresholds:** {desc.thresholds_explained}")
                lines.append("")

    # ------------------------------------------------------------------
    # 4. Quick Reference section (REND-05)
    # ------------------------------------------------------------------
    lines.append("## Quick Reference: What to Check During an Incident")
    lines.append("")
    for i, item in enumerate(quick_ref.checklist, 1):
        lines.append(f"{i}. {item}")
    lines.append("")

    return "\n".join(lines)
