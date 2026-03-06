"""
Tests for dashboard_describer.ai_client.

Tests for chunking and schema validation run without API calls.
The retry test mocks the Anthropic client.
"""
import pytest
from unittest.mock import MagicMock, patch
from dashboard_describer.models import PanelModel, RowModel, DashboardModel, VariableModel
from dashboard_describer.ai_client import (
    AIClient,
    _chunk_row,
    PanelDescription,
    RowDescriptions,
    DashboardOverview,
    QuickReference,
)
from anthropic import RateLimitError
import httpx


def _make_panel(panel_id: int) -> PanelModel:
    return PanelModel(id=panel_id, title=f"Panel {panel_id}", type="graph")


def _make_row(num_panels: int) -> RowModel:
    panels = [_make_panel(i) for i in range(num_panels)]
    return RowModel(title="Test Row", panels=panels)


# ---------------------------------------------------------------------------
# _chunk_row tests
# ---------------------------------------------------------------------------

def test_chunk_row_splits_large_row():
    row = _make_row(12)
    chunks = _chunk_row(row)
    assert len(chunks) == 2
    assert len(chunks[0]) == 8
    assert len(chunks[1]) == 4


def test_chunk_row_empty():
    row = _make_row(0)
    chunks = _chunk_row(row)
    assert chunks == []


# ---------------------------------------------------------------------------
# Schema validation test
# ---------------------------------------------------------------------------

def test_row_descriptions_schema():
    pd = PanelDescription(
        panel_id=1,
        what_it_shows="CPU usage over time",
        when_to_worry="Alert when above 80%",
        thresholds_explained="Red above 80%, yellow above 60%",
    )
    rd = RowDescriptions(
        panel_descriptions=[pd],
        how_panels_relate="All panels track compute resource saturation",
    )
    assert rd.panel_descriptions[0].panel_id == 1


# ---------------------------------------------------------------------------
# Retry test (mock-based)
# ---------------------------------------------------------------------------

def test_retry_on_rate_limit():
    mock_http_response = httpx.Response(
        429, request=httpx.Request("POST", "https://api.anthropic.com")
    )
    rate_limit_err = RateLimitError(
        "rate limit", response=mock_http_response, body={}
    )

    mock_parsed = RowDescriptions(
        panel_descriptions=[
            PanelDescription(
                panel_id=1,
                what_it_shows="test",
                when_to_worry="always",
            )
        ],
        how_panels_relate="related",
    )

    mock_response = MagicMock()
    mock_response.parsed_output = mock_parsed

    client = AIClient()

    call_results = [rate_limit_err, mock_response]

    def fake_parse_call(**kwargs):
        result = call_results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    with patch.object(client._client.messages, "parse", side_effect=fake_parse_call):
        row = _make_row(1)
        result = client.describe_row(row, row.panels)

    assert result is not None
    assert client.call_count == 2
