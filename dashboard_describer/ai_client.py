"""
AI client for generating structured dashboard descriptions via Anthropic Claude.

All Claude API logic lives here. Consumers (renderer, CLI) import the response
schemas and AIClient from this module.
"""
import os
from typing import Optional

from pydantic import BaseModel
from anthropic import Anthropic, RateLimitError
from tenacity import retry, stop_after_attempt, wait_random_exponential, retry_if_exception_type

from dashboard_describer.models import DashboardModel, RowModel, PanelModel

MAX_PANELS_PER_BATCH = 8
MODEL = "claude-sonnet-4-6"


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class PanelDescription(BaseModel):
    panel_id: int
    what_it_shows: str
    when_to_worry: str
    thresholds_explained: Optional[str] = None


class RowDescriptions(BaseModel):
    panel_descriptions: list[PanelDescription]
    how_panels_relate: str


class DashboardOverview(BaseModel):
    purpose: str
    variable_purposes: dict[str, str]


class QuickReference(BaseModel):
    checklist: list[str]


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def _chunk_row(row: RowModel, max_size: int = MAX_PANELS_PER_BATCH) -> list[list[PanelModel]]:
    """Split row.panels into sublists no larger than max_size."""
    panels = row.panels
    if not panels:
        return []
    return [panels[i:i + max_size] for i in range(0, len(panels), max_size)]


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

def _build_row_prompt(row: RowModel, panels: list[PanelModel]) -> str:
    panel_lines = []
    for idx, panel in enumerate(panels, 1):
        exprs = [q.expr for q in panel.queries if q.expr]
        expr_str = "; ".join(exprs) if exprs else "N/A"
        threshold_str = ""
        if panel.thresholds:
            steps = ", ".join(
                f"{s.color}={s.value}" for s in panel.thresholds.steps
            )
            threshold_str = f"\n    Thresholds: {steps}"
        panel_lines.append(
            f"  {idx}. Panel id={panel.id}, title=\"{panel.title}\", type={panel.type}, "
            f"unit={panel.unit}, queries=[{expr_str}]{threshold_str}"
        )
    panels_text = "\n".join(panel_lines)

    return (
        f"Row: {row.title}\n\n"
        f"Panels in this row:\n{panels_text}\n\n"
        "Always name the specific metric and threshold value; never use generic phrases like "
        "'if values are high'.\n\n"
        "For each panel, provide:\n"
        "- what_it_shows: plain-language explanation of the PromQL query\n"
        "- when_to_worry: specific threshold and action guidance\n"
        "- thresholds_explained: only include if the panel has threshold steps\n\n"
        "Also provide how_panels_relate: a cross-panel insight for this row."
    )


def _build_overview_prompt(dashboard: DashboardModel) -> str:
    var_lines = []
    for var in dashboard.variables:
        var_lines.append(
            f"  - name={var.name}, type={var.type}, query={var.query}"
        )
    vars_text = "\n".join(var_lines) if var_lines else "  (none)"

    return (
        f"Dashboard: {dashboard.title}\n"
        f"Description: {dashboard.description or 'N/A'}\n"
        f"Tags: {', '.join(dashboard.tags) if dashboard.tags else 'none'}\n"
        f"Time range: {dashboard.time_from} to {dashboard.time_to}\n"
        f"Refresh: {dashboard.refresh or 'N/A'}\n\n"
        f"Variables:\n{vars_text}\n\n"
        "Provide:\n"
        "- purpose: 1-2 sentence summary of what this dashboard monitors\n"
        "- variable_purposes: one sentence per variable explaining its role"
    )


def _build_quick_ref_prompt(dashboard: DashboardModel) -> str:
    row_titles = [r.title for r in dashboard.rows]
    all_panel_titles = [p.title for r in dashboard.rows for p in r.panels]

    return (
        f"Dashboard: {dashboard.title}\n\n"
        f"Rows: {', '.join(row_titles) if row_titles else 'none'}\n\n"
        f"Panels: {', '.join(all_panel_titles) if all_panel_titles else 'none'}\n\n"
        "Be specific to this dashboard's metrics and panels.\n\n"
        "Provide a checklist of 5-8 ordered incident response steps for an on-call engineer."
    )


# ---------------------------------------------------------------------------
# AIClient
# ---------------------------------------------------------------------------

class AIClient:
    def __init__(self):
        self._client = Anthropic()
        self._call_count = 0

    @retry(
        retry=retry_if_exception_type(RateLimitError),
        wait=wait_random_exponential(min=1, max=60),
        stop=stop_after_attempt(6),
        reraise=True,
    )
    def _parse(self, prompt: str, output_format):
        self._call_count += 1
        try:
            response = self._client.messages.parse(
                model=MODEL,
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}],
                output_format=output_format,
            )
        except AttributeError:
            response = self._client.beta.messages.parse(
                model=MODEL,
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}],
                output_format=output_format,
                betas=["structured-outputs-2025-11-13"],
            )
        return response.parsed_output

    def describe_row(self, row: RowModel, panels: list[PanelModel]) -> RowDescriptions:
        return self._parse(_build_row_prompt(row, panels), RowDescriptions)

    def describe_overview(self, dashboard: DashboardModel) -> DashboardOverview:
        return self._parse(_build_overview_prompt(dashboard), DashboardOverview)

    def describe_quick_reference(self, dashboard: DashboardModel) -> QuickReference:
        return self._parse(_build_quick_ref_prompt(dashboard), QuickReference)

    @property
    def call_count(self) -> int:
        return self._call_count
