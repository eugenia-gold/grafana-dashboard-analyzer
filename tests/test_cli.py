import pytest
import subprocess
import sys
import os

pytestmark = pytest.mark.xfail(reason="describe.py not yet implemented", strict=False)

FIXTURE = "tests/fixtures/simple_dashboard.json"


def test_stdout_output(tmp_path):
    """CLI-01: describe.py prints markdown to stdout."""
    result = subprocess.run(
        [sys.executable, "describe.py", FIXTURE],
        capture_output=True, text=True,
        env={**os.environ, "ANTHROPIC_API_KEY": "test-key"},
    )
    assert result.returncode == 0
    assert "# " in result.stdout  # markdown header present
    assert result.stdout.strip() != ""


def test_file_output(tmp_path):
    """CLI-02: describe.py -o file.md writes file."""
    out = tmp_path / "output.md"
    result = subprocess.run(
        [sys.executable, "describe.py", FIXTURE, "-o", str(out)],
        capture_output=True, text=True,
        env={**os.environ, "ANTHROPIC_API_KEY": "test-key"},
    )
    assert result.returncode == 0
    assert out.exists()
    assert out.read_text().strip() != ""


def test_directory_output(tmp_path):
    """CLI-03: describe.py processes all .json files in a directory."""
    import shutil
    fixture_dir = tmp_path / "dashboards"
    fixture_dir.mkdir()
    shutil.copy(FIXTURE, fixture_dir / "dashboard1.json")
    shutil.copy(FIXTURE, fixture_dir / "dashboard2.json")
    out_dir = tmp_path / "output"
    result = subprocess.run(
        [sys.executable, "describe.py", str(fixture_dir), "-o", str(out_dir)],
        capture_output=True, text=True,
        env={**os.environ, "ANTHROPIC_API_KEY": "test-key"},
    )
    assert result.returncode == 0
    md_files = list(out_dir.glob("*.md"))
    assert len(md_files) == 2


def test_progress_on_stderr(tmp_path):
    """CLI-04: Rich progress output goes to stderr not stdout."""
    result = subprocess.run(
        [sys.executable, "describe.py", FIXTURE],
        capture_output=True, text=True,
        env={**os.environ, "ANTHROPIC_API_KEY": "test-key"},
    )
    # stdout should be clean markdown, no Rich escape codes
    assert "\x1b[" not in result.stdout


def test_summary_output(tmp_path):
    """CLI-05: Summary includes panel count and API call count."""
    result = subprocess.run(
        [sys.executable, "describe.py", FIXTURE],
        capture_output=True, text=True,
        env={**os.environ, "ANTHROPIC_API_KEY": "test-key"},
    )
    # Summary goes to stderr
    assert "panels" in result.stderr.lower() or "api" in result.stderr.lower()
