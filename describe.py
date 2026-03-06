#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn

from dashboard_describer.ai_client import AIClient, RowDescriptions, _chunk_row
from dashboard_describer.parser import parse_dashboard
from dashboard_describer.renderer import render_guide

console = Console(stderr=True)  # ALL rich output to stderr


def _process_single(input_path: Path, ai: AIClient) -> tuple[str, int]:
    """Parse, generate AI descriptions, render. Returns (markdown, panel_count)."""
    data = json.loads(input_path.read_text())
    dashboard = parse_dashboard(data)

    total_panels = sum(len(row.panels) for row in dashboard.rows)
    total_rows = len(dashboard.rows)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total} rows"),
        console=console,
    ) as progress:
        task_id = progress.add_task(f"[cyan]{dashboard.title}[/cyan]", total=total_rows + 2)

        # Step 1: Overview
        progress.update(task_id, description="[cyan]Generating overview...[/cyan]")
        overview = ai.describe_overview(dashboard)
        progress.advance(task_id)

        # Step 2: Per-row descriptions (chunked, no double API calls)
        row_results = {}
        for row in dashboard.rows:
            progress.update(task_id, description=f"[cyan]{row.title}[/cyan]")
            chunks = _chunk_row(row)
            if not chunks:
                progress.advance(task_id)
                continue
            all_descs = []
            first_how_relates = ""
            for i, chunk in enumerate(chunks):
                result = ai.describe_row(row, chunk)
                all_descs.extend(result.panel_descriptions)
                if i == 0:
                    first_how_relates = result.how_panels_relate
            row_results[row.title] = RowDescriptions(
                panel_descriptions=all_descs,
                how_panels_relate=first_how_relates,
            )
            progress.advance(task_id)
            progress.update(task_id, description=f"[green]✓ {row.title}[/green]")

        # Step 3: Quick reference
        progress.update(task_id, description="[cyan]Generating quick reference...[/cyan]")
        quick_ref = ai.describe_quick_reference(dashboard)
        progress.advance(task_id)

    markdown = render_guide(dashboard, overview, row_results, quick_ref)
    return markdown, total_panels


def _print_summary(title: str, panel_count: int, api_calls: int, output_path: str) -> None:
    console.print(f"\n[bold green]Done![/bold green] {title}")
    console.print(f"  Panels: {panel_count}")
    console.print(f"  API calls: {api_calls}")
    console.print(f"  Output: {output_path}")


@click.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.option("-o", "--output", "output_path", default=None,
              help="Output file (single) or directory (batch). Defaults to stdout.")
def main(input_path: str, output_path: str | None) -> None:
    """Generate a Grafana dashboard description guide from a JSON file or directory."""
    load_dotenv()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise click.ClickException("ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")

    ai = AIClient()
    input_p = Path(input_path)

    if input_p.is_dir():
        # Batch mode: process all .json files
        json_files = sorted(input_p.glob("*.json"))
        if not json_files:
            raise click.ClickException(f"No .json files found in {input_p}")
        out_dir = Path(output_path) if output_path else None
        if out_dir:
            out_dir.mkdir(parents=True, exist_ok=True)
        total_panels = 0
        for jf in json_files:
            console.print(f"\n[bold]Processing:[/bold] {jf.name}")
            md, panels = _process_single(jf, ai)
            total_panels += panels
            if out_dir:
                out_file = out_dir / (jf.stem + "-guide.md")
                out_file.write_text(md)
                _print_summary(jf.stem, panels, ai.call_count, str(out_file))
            else:
                click.echo(md)
                _print_summary(jf.stem, panels, ai.call_count, "stdout")
    else:
        # Single file mode
        md, panels = _process_single(input_p, ai)
        if output_path:
            Path(output_path).write_text(md)
            _print_summary(input_p.stem, panels, ai.call_count, output_path)
        else:
            click.echo(md)
            _print_summary(input_p.stem, panels, ai.call_count, "stdout")


if __name__ == "__main__":
    main()
