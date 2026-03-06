import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from click.testing import CliRunner

from describe import main
from dashboard_describer.ai_client import (
    DashboardOverview,
    RowDescriptions,
    PanelDescription,
    QuickReference,
)

FIXTURE = Path("tests/fixtures/simple_dashboard.json")


def _make_mock_ai():
    """Create a mock AIClient with realistic return values."""
    ai = MagicMock()
    ai.call_count = 4

    ai.describe_overview.return_value = DashboardOverview(
        purpose="Monitors Kubernetes pod CPU, memory, and network metrics.",
        variable_purposes={"namespace": "Filters all panels to a specific Kubernetes namespace."},
    )

    def mock_describe_row(row, panels):
        descs = [
            PanelDescription(
                panel_id=p.id,
                what_it_shows=f"Shows {p.title} metric via PromQL.",
                when_to_worry="Worry when above 80%.",
                thresholds_explained="Red threshold at 80." if p.thresholds else None,
            )
            for p in panels
        ]
        return RowDescriptions(
            panel_descriptions=descs,
            how_panels_relate="These panels together show resource saturation.",
        )

    ai.describe_row.side_effect = mock_describe_row
    ai.describe_quick_reference.return_value = QuickReference(
        checklist=[
            "Check CPU usage panel for throttling.",
            "Check memory working set against limits.",
            "Verify network error rates are near zero.",
        ]
    )
    return ai


@patch("describe.AIClient")
def test_stdout_output(mock_ai_class, tmp_path):
    """CLI-01: describe.py prints markdown to stdout."""
    mock_ai_class.return_value = _make_mock_ai()
    runner = CliRunner()
    result = runner.invoke(main, [str(FIXTURE)], env={"ANTHROPIC_API_KEY": "test-key"})
    assert result.exit_code == 0, result.output
    assert "# " in result.output  # markdown header present
    assert result.output.strip() != ""


@patch("describe.AIClient")
def test_file_output(mock_ai_class, tmp_path):
    """CLI-02: describe.py -o file.md writes file."""
    mock_ai_class.return_value = _make_mock_ai()
    out = tmp_path / "output.md"
    runner = CliRunner()
    result = runner.invoke(
        main, [str(FIXTURE), "-o", str(out)],
        env={"ANTHROPIC_API_KEY": "test-key"},
    )
    assert result.exit_code == 0, result.output
    assert out.exists()
    assert out.read_text().strip() != ""


@patch("describe.AIClient")
def test_directory_output(mock_ai_class, tmp_path):
    """CLI-03: describe.py processes all .json files in a directory."""
    import shutil
    mock_ai_class.return_value = _make_mock_ai()
    fixture_dir = tmp_path / "dashboards"
    fixture_dir.mkdir()
    shutil.copy(FIXTURE, fixture_dir / "dashboard1.json")
    shutil.copy(FIXTURE, fixture_dir / "dashboard2.json")
    out_dir = tmp_path / "output"
    runner = CliRunner()
    result = runner.invoke(
        main, [str(fixture_dir), "-o", str(out_dir)],
        env={"ANTHROPIC_API_KEY": "test-key"},
    )
    assert result.exit_code == 0, result.output
    md_files = list(out_dir.glob("*.md"))
    assert len(md_files) == 2


@patch("describe.AIClient")
def test_progress_on_stderr(mock_ai_class, tmp_path):
    """CLI-04: Rich progress output goes to stderr not stdout."""
    mock_ai_class.return_value = _make_mock_ai()
    runner = CliRunner()
    result = runner.invoke(main, [str(FIXTURE)], env={"ANTHROPIC_API_KEY": "test-key"})
    # stdout should be clean markdown, no Rich escape codes
    assert "\x1b[" not in result.output


@patch("describe.AIClient")
def test_summary_output(mock_ai_class, tmp_path):
    """CLI-05: Summary includes panel count and API call count."""
    mock_ai_class.return_value = _make_mock_ai()
    runner = CliRunner()
    result = runner.invoke(main, [str(FIXTURE)], env={"ANTHROPIC_API_KEY": "test-key"})
    # Summary output (Rich console prints to stderr, CliRunner captures combined output)
    assert "panels" in result.output.lower() or "api" in result.output.lower()
