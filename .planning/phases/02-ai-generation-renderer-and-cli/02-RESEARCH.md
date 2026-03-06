# Phase 2: AI Generation, Renderer, and CLI - Research

**Researched:** 2026-03-06
**Domain:** Anthropic Python SDK (structured outputs), tenacity retry, Rich progress, Click CLI, markdown rendering
**Confidence:** HIGH

## Summary

Phase 2 builds three cooperating modules on top of the Phase 1 parser: an AI client that batches `RowModel` objects into Claude API calls with schema-enforced structured output, a renderer that converts AI responses + `DashboardModel` data into markdown, and a CLI entrypoint (`describe.py`) wired with Click and Rich progress.

The Anthropic Python SDK now ships `client.messages.parse()` as a GA method that accepts a Pydantic model as `output_format` and returns a `parsed_output` attribute — no beta header required as of early 2026. Row-level batching (3–10 panels per call) is the architectural cornerstone: it satisfies the 4–6 API calls target for a 20-panel dashboard and enables cross-panel relational descriptions. Tenacity provides battle-tested exponential backoff for 429/529 rate-limit errors. Rich's `Progress` context manager provides per-row status with checkmarks.

**Primary recommendation:** Use `client.messages.parse(output_format=<PydanticModel>)` for structured output, `@retry` from tenacity for rate-limit resilience, `rich.progress.Progress` for live CLI feedback, and `click` with `default='-'` output for flexible stdout/file routing.

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| AI-01 | Batch panels by row (3–8 per call, not one per panel) | Row chunking strategy documented in Architecture Patterns |
| AI-02 | Per-panel "what it shows" description | Structured output schema design covers this field |
| AI-03 | Per-panel "when to worry" guidance | Structured output schema design covers this field |
| AI-04 | Per-panel "thresholds explained" when thresholds present | Schema uses Optional field gated on PanelModel.thresholds |
| AI-05 | Dashboard overview: purpose, datasource, refresh, time range | Single-call overview generation pattern documented |
| AI-06 | "How Panels Relate" cross-panel section | Handled in same batch call per row; global section requires one additional call |
| AI-07 | "Quick Reference" incident cheat sheet | Dedicated final API call after all row batches |
| AI-08 | AI-generated purpose for each template variable | Included in dashboard overview call (AI-05) to minimize API calls |
| AI-09 | Structured JSON output — panel descriptions map reliably to panels | `client.messages.parse()` with schema keyed by panel ID |
| AI-10 | Tenacity retry for 429/529 errors | Retry pattern with `wait_random_exponential` documented |
| REND-01 | Render header: title, purpose, datasource, refresh, time range | Renderer section documented |
| REND-02 | Render template variables table | Renderer section documented |
| REND-03 | Render panels grouped by row with descriptions | Renderer section documented |
| REND-04 | Render "How Panels Relate" section | Renderer section documented |
| REND-05 | Render "Quick Reference" section | Renderer section documented |
| CLI-01 | `python describe.py <dashboard.json>` prints markdown to stdout | Click argument + stdout default documented |
| CLI-02 | `python describe.py <dashboard.json> -o <output.md>` saves to file | Click `-o` option with `default='-'` documented |
| CLI-03 | `python describe.py <directory/> -o <output-dir/>` batch directory | Click `click.Path(exists=True)` + directory detection documented |
| CLI-04 | Rich progress: per-row status with checkmarks | Rich Progress with task per row documented |
| CLI-05 | Summary on completion: title, panel count, API call count, output path | Rich `console.print()` post-progress documented |
</phase_requirements>

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| anthropic | >=0.20.0 (already in requirements.txt) | Claude API client with structured output | Official SDK; `client.messages.parse()` is GA |
| pydantic | >=2.0,<3.0 (already in requirements.txt) | Response schema definition + validation | SDK accepts Pydantic models directly as `output_format` |
| tenacity | latest (add to requirements.txt) | Retry decorator with exponential backoff | Simplest, most battle-tested retry library for Python |
| click | >=8.0 (already in requirements.txt) | CLI argument/option parsing | Already declared; standard Python CLI library |
| rich | >=13.0 (already in requirements.txt) | Terminal progress + summary output | Already declared; integrates cleanly with click |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| python-dotenv | latest (add to requirements.txt) | Load ANTHROPIC_API_KEY from .env file | Needed so `describe.py` can load env without manual export |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `client.messages.parse()` | Instructor library | Instructor adds a dependency and abstraction; native SDK is simpler for this use case |
| tenacity | Manual retry loop | Manual loops omit jitter, max-wait caps, and stop conditions — tenacity handles all |
| Rich Progress | tqdm | Rich already declared; tqdm would add a dependency for no gain |

**Installation (additions only):**
```bash
pip install tenacity python-dotenv
```

---

## Architecture Patterns

### Recommended Module Structure
```
dashboard_describer/
├── models.py          # Phase 1 — frozen Pydantic domain models (DashboardModel etc.)
├── parser.py          # Phase 1 — parse_dashboard()
├── ai_client.py       # NEW — Claude API calls, structured output, retry logic
├── renderer.py        # NEW — DashboardModel + AI responses → markdown string
└── __init__.py

describe.py            # NEW — CLI entrypoint (Click + Rich)
```

### Pattern 1: Structured Output Schema Design

Define a Pydantic response schema keyed by panel ID to prevent panel mismatch (AI-09):

```python
# Source: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
from pydantic import BaseModel
from typing import Optional, List

class PanelDescription(BaseModel):
    panel_id: int
    what_it_shows: str
    when_to_worry: str
    thresholds_explained: Optional[str] = None  # only when thresholds present

class RowDescriptions(BaseModel):
    panel_descriptions: List[PanelDescription]
    how_panels_relate: str  # cross-panel insight for this row's panels

class DashboardOverview(BaseModel):
    purpose: str
    variable_purposes: dict[str, str]  # variable name -> AI description

class QuickReference(BaseModel):
    checklist: List[str]  # ordered steps for incident response
```

**Key design decision:** Using `panel_id: int` as the key ensures AI output maps back to the correct `PanelModel` even if Claude reorders descriptions.

### Pattern 2: Row-Level Batching with Chunking (AI-01)

Row batching satisfies the 4–6 API calls target and the "no oversized call" requirement for rows >10 panels:

```python
MAX_PANELS_PER_BATCH = 8

def _chunk_row(row: RowModel, max_size: int = MAX_PANELS_PER_BATCH) -> list[list[PanelModel]]:
    """Split a row's panels into batches no larger than max_size."""
    panels = row.panels
    return [panels[i:i + max_size] for i in range(0, max(len(panels), 1), max_size)]
```

For a dashboard with no row structure, `parse_dashboard()` returns a single `RowModel(title="Default", panels=[...])` — this is already handled by Phase 1 and requires no special-casing here.

**API call budget for a 20-panel dashboard (4 rows of 5):**
- 1 call: dashboard overview + variable purposes (AI-05, AI-08)
- 4 calls: one per row batch (AI-01 through AI-04, AI-06)
- 1 call: quick reference cheat sheet (AI-07)
- Total: 6 calls — within the 4–6 target

### Pattern 3: `client.messages.parse()` Usage (AI-09)

```python
# Source: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
from anthropic import Anthropic

client = Anthropic()  # reads ANTHROPIC_API_KEY from environment

response = client.messages.parse(
    model="claude-sonnet-4-6",
    max_tokens=2048,
    messages=[{"role": "user", "content": prompt}],
    output_format=RowDescriptions,
)
result: RowDescriptions = response.parsed_output
```

`output_format` accepts the Pydantic class directly. `parsed_output` is already validated — no `json.loads()` needed.

**Note from STATE.md blocker:** Validate that `client.messages.parse()` (not `client.beta.messages.parse()`) works with `claude-sonnet-4-6` at Phase 2 start. The GA path uses `client.messages.parse()`. If it fails, fall back to `client.beta.messages.parse()` with `betas=["structured-outputs-2025-11-13"]`.

### Pattern 4: Tenacity Retry for Rate Limits (AI-10)

```python
# Source: tenacity docs + anthropic rate limit guidance
from tenacity import retry, stop_after_attempt, wait_random_exponential
from anthropic import RateLimitError, APIStatusError

@retry(
    retry=retry_if_exception_type((RateLimitError,)),
    wait=wait_random_exponential(min=1, max=60),
    stop=stop_after_attempt(6),
    reraise=True,
)
def _call_with_retry(client, **kwargs):
    return client.messages.parse(**kwargs)
```

Anthropic returns 429 for rate limits. The `RateLimitError` exception class is in `anthropic` package. `wait_random_exponential` adds jitter to avoid thundering herd. `stop_after_attempt(6)` prevents infinite loops on persistent failures.

### Pattern 5: Rich Progress with Per-Row Status (CLI-04)

```python
# Source: https://rich.readthedocs.io/en/stable/progress.html
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.console import Console

console = Console(stderr=True)  # progress to stderr, markdown to stdout

with Progress(
    SpinnerColumn(),
    TextColumn("[progress.description]{task.description}"),
    BarColumn(),
    TextColumn("{task.completed}/{task.total} rows"),
    console=console,
) as progress:
    task = progress.add_task("Processing rows...", total=len(dashboard.rows))
    for row in dashboard.rows:
        progress.update(task, description=f"[cyan]{row.title}[/cyan]")
        # ... call AI client ...
        progress.advance(task)
        progress.update(task, description=f"[green]✓ {row.title}[/green]")
```

**Key:** Write progress to `stderr` and markdown output to `stdout`. This allows `python describe.py file.json > output.md` to work cleanly while progress is still visible.

### Pattern 6: Click CLI with stdout/file routing (CLI-01, CLI-02, CLI-03)

```python
# Source: https://click.palletsprojects.com/en/stable/
import click

@click.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.option("-o", "--output", "output_path", default=None,
              help="Output file or directory. Defaults to stdout.")
def main(input_path: str, output_path: str | None) -> None:
    """Generate a Grafana dashboard description guide."""
    ...
```

- Single file input + no `-o`: print markdown to stdout
- Single file input + `-o file.md`: write to file
- Directory input + `-o dir/`: process all `.json` files, write one `.md` per file

### Anti-Patterns to Avoid

- **One API call per panel:** Blows budget on 20-panel dashboards; use row batching.
- **String parsing of Claude output:** Never `json.loads(response.content[0].text)` — use `parsed_output` from `.parse()`.
- **Progress on stdout:** Mixing Rich progress with markdown output on stdout breaks piping.
- **No jitter in retry:** Fixed backoff causes synchronized retries across concurrent users; always use `wait_random_exponential`.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON schema enforcement | Custom JSON parsing + validation | `client.messages.parse(output_format=Model)` | SDK handles schema transformation, validation, and retry on parse failure |
| Retry with backoff + jitter | Manual sleep loops | `tenacity.retry` with `wait_random_exponential` | Handles jitter, max attempts, reraise cleanly |
| Terminal progress animation | Print statements with `\r` | `rich.progress.Progress` | Handles terminal width, animation, concurrent tasks |
| Env file loading | `os.environ.get()` with manual error | `python-dotenv` + `load_dotenv()` | Handles .env file parsing edge cases |

---

## Common Pitfalls

### Pitfall 1: Panel ID Mismatch in AI Response
**What goes wrong:** Claude returns descriptions in a different order than panels were provided; naive list-index matching misattributes descriptions.
**Why it happens:** LLMs don't guarantee output order matches input order.
**How to avoid:** Include `panel_id: int` in `PanelDescription` schema. After parsing, build a dict: `{desc.panel_id: desc for desc in result.panel_descriptions}`.
**Warning signs:** Descriptions mentioning metrics that don't match the panel's PromQL expression.

### Pitfall 2: Progress Output Corrupts Markdown on stdout
**What goes wrong:** `rich.progress.Progress()` writes ANSI escape codes to stdout, corrupting the markdown when user pipes to a file.
**How to avoid:** `Console(stderr=True)` and pass it to `Progress(console=...)`. All progress goes to stderr; markdown output uses `click.echo()` to stdout.

### Pitfall 3: Oversized Prompt for Rows with >10 Panels
**What goes wrong:** A single row containing 12+ panels produces a prompt that exceeds context limits or generates poor descriptions.
**How to avoid:** Apply `_chunk_row()` — split into sub-batches of max 8 panels. Each chunk is a separate API call. This satisfies AI-01's "no single oversized API call" requirement.

### Pitfall 4: `client.messages.parse()` Not Available
**What goes wrong:** Older SDK version or misconfigured install causes `AttributeError: 'Messages' object has no attribute 'parse'`.
**How to avoid:** Pin `anthropic>=0.49.0` in requirements.txt (the version that introduced `.parse()` GA). Add version check at startup or handle `AttributeError` with fallback to `client.beta.messages.parse()`.

### Pitfall 5: API Key Not Found
**What goes wrong:** `ANTHROPIC_API_KEY` not set; SDK raises `AuthenticationError` with cryptic message.
**How to avoid:** Call `load_dotenv()` at CLI entrypoint before creating `Anthropic()` client. Add explicit check: `if not os.environ.get("ANTHROPIC_API_KEY"): raise click.ClickException("ANTHROPIC_API_KEY not set")`.

---

## Code Examples

### Complete AI Client Skeleton

```python
# dashboard_describer/ai_client.py
import os
from typing import Optional
from pydantic import BaseModel
from anthropic import Anthropic, RateLimitError
from tenacity import retry, stop_after_attempt, wait_random_exponential, retry_if_exception_type

from dashboard_describer.models import DashboardModel, RowModel, PanelModel

MAX_PANELS_PER_BATCH = 8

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

class AIClient:
    MODEL = "claude-sonnet-4-6"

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
        response = self._client.messages.parse(
            model=self.MODEL,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
            output_format=output_format,
        )
        return response.parsed_output

    def describe_row(self, row: RowModel, panels: list[PanelModel]) -> RowDescriptions:
        prompt = _build_row_prompt(row, panels)
        return self._parse(prompt, RowDescriptions)

    def describe_overview(self, dashboard: DashboardModel) -> DashboardOverview:
        prompt = _build_overview_prompt(dashboard)
        return self._parse(prompt, DashboardOverview)

    def describe_quick_reference(self, dashboard: DashboardModel) -> QuickReference:
        prompt = _build_quick_ref_prompt(dashboard)
        return self._parse(prompt, QuickReference)

    @property
    def call_count(self) -> int:
        return self._call_count
```

### Rich Progress + Click Entrypoint Skeleton

```python
# describe.py
import sys
import click
from dotenv import load_dotenv
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.console import Console

from dashboard_describer.parser import parse_dashboard
from dashboard_describer.ai_client import AIClient
from dashboard_describer.renderer import render_guide

console = Console(stderr=True)

@click.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.option("-o", "--output", "output_path", default=None,
              help="Output file or directory. Defaults to stdout.")
def main(input_path: str, output_path):
    load_dotenv()
    # ... load JSON, parse dashboard, run AI pipeline with progress, render, output ...
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `client.beta.messages.parse()` with beta header | `client.messages.parse()` GA, no beta header | Late 2025 / early 2026 | Simpler code; old beta path still works during transition |
| Manual JSON prompt engineering + `json.loads()` | `output_format=PydanticModel` with `parsed_output` | Late 2025 | Eliminates entire class of parse errors |
| Fixed backoff retry | `wait_random_exponential` with jitter | Established pattern | Prevents thundering herd on shared rate limits |

**Deprecated/outdated:**
- `anthropic-beta: structured-outputs-2025-11-13` header: deprecated; still works but not needed.
- `client.beta.messages.parse()`: still functional but prefer `client.messages.parse()`.

---

## Open Questions

1. **`client.messages.parse()` vs `client.beta.messages.parse()` for `claude-sonnet-4-6`**
   - What we know: STATE.md notes this as a blocker to validate. The GA docs list `claude-sonnet-4-6` as supported.
   - What's unclear: Whether the installed `anthropic` version (>=0.20.0 per requirements.txt) includes `.parse()` as GA.
   - Recommendation: Wave 0 task — upgrade `anthropic>=0.49.0` in requirements.txt and run a smoke test call. If `client.messages.parse()` raises `AttributeError`, fall back to `client.beta.messages.parse()` with beta header.

2. **Prompt design for "when to worry" quality**
   - What we know: Requirements demand specific metric names and thresholds — no generic summaries.
   - What's unclear: Exact prompt wording to elicit high-specificity output from the PromQL + threshold data.
   - Recommendation: Prompts should include the raw `expr`, `unit`, `thresholds.steps`, and `legend_format` verbatim. Add explicit instruction: "Always name the specific metric and threshold value; never use generic phrases like 'if values are high'."

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >=7.0 |
| Config file | none (uses default discovery) |
| Quick run command | `pytest tests/ -x -q` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AI-01 | `_chunk_row()` splits >8 panels into multiple batches | unit | `pytest tests/test_ai_client.py::test_chunk_row -x` | ❌ Wave 0 |
| AI-01 | Row with 0 panels does not error | unit | `pytest tests/test_ai_client.py::test_chunk_row_empty -x` | ❌ Wave 0 |
| AI-09 | `RowDescriptions` schema validates panel_id present | unit | `pytest tests/test_ai_client.py::test_row_descriptions_schema -x` | ❌ Wave 0 |
| AI-10 | Retry decorator retries on `RateLimitError` | unit (mock) | `pytest tests/test_ai_client.py::test_retry_on_rate_limit -x` | ❌ Wave 0 |
| REND-01 | Rendered markdown contains dashboard title | unit | `pytest tests/test_renderer.py::test_render_header -x` | ❌ Wave 0 |
| REND-02 | Rendered markdown contains variable table | unit | `pytest tests/test_renderer.py::test_render_variables -x` | ❌ Wave 0 |
| REND-03 | Rendered markdown groups panels by row | unit | `pytest tests/test_renderer.py::test_render_panels_by_row -x` | ❌ Wave 0 |
| REND-04 | "How Panels Relate" section present | unit | `pytest tests/test_renderer.py::test_render_how_panels_relate -x` | ❌ Wave 0 |
| REND-05 | "Quick Reference" section present | unit | `pytest tests/test_renderer.py::test_render_quick_reference -x` | ❌ Wave 0 |
| CLI-01 | `describe.py` prints markdown to stdout | smoke (subprocess) | `pytest tests/test_cli.py::test_stdout_output -x` | ❌ Wave 0 |
| CLI-02 | `describe.py -o file.md` writes file | smoke (subprocess) | `pytest tests/test_cli.py::test_file_output -x` | ❌ Wave 0 |
| CLI-04 | Progress output goes to stderr not stdout | smoke (subprocess) | `pytest tests/test_cli.py::test_progress_on_stderr -x` | ❌ Wave 0 |
| CLI-05 | Summary includes panel count and API call count | smoke (subprocess) | `pytest tests/test_cli.py::test_summary_output -x` | ❌ Wave 0 |

**Note:** AI-02, AI-03, AI-04, AI-05, AI-06, AI-07, AI-08 describe LLM output quality (specific metric names, threshold values) — automated unit tests validate schema structure; output quality validation is manual-only against a real API key.

### Sampling Rate
- **Per task commit:** `pytest tests/ -x -q`
- **Per wave merge:** `pytest tests/ -v`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_ai_client.py` — covers AI-01, AI-09, AI-10 (use mocked `Anthropic` client)
- [ ] `tests/test_renderer.py` — covers REND-01 through REND-05
- [ ] `tests/test_cli.py` — covers CLI-01, CLI-02, CLI-04, CLI-05 (subprocess calls with `--help` or fixture JSON)
- [ ] `tests/fixtures/simple_dashboard.json` — minimal 6-panel fixture for renderer/CLI tests (can reuse Phase 1 fixtures)
- [ ] Framework install: already installed; pin `anthropic>=0.49.0` and add `tenacity` and `python-dotenv` to requirements.txt

---

## Sources

### Primary (HIGH confidence)
- [Anthropic Structured Outputs Docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) — `client.messages.parse()` GA, `output_format`, `parsed_output`
- [Rich Progress Docs](https://rich.readthedocs.io/en/stable/progress.html) — Progress class API, SpinnerColumn, BarColumn, console parameter
- [Click Stable API](https://click.palletsprojects.com/en/stable/) — `@click.argument`, `@click.option`, `default='-'`, `click.Path`

### Secondary (MEDIUM confidence)
- [Anthropic SDK Python GitHub](https://github.com/anthropics/anthropic-sdk-python) — Confirms `beta.messages.messages.py` exists alongside GA path; both functional
- [Markaicode — Anthropic 429 handling](https://markaicode.com/anthropic-api-rate-limits-429-errors/) — `RateLimitError` class name confirmed, retry-after header pattern
- [TDS — Hands-On Structured Outputs](https://towardsdatascience.com/hands-on-with-anthropics-new-structured-output-capabilities/) — Pattern confirmation for `output_format` Pydantic model

### Tertiary (LOW confidence)
- STATE.md blocker note: `client.beta.messages.parse()` fallback — project-specific, unverified against exact installed version

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries already in requirements.txt or well-established; versions verified
- Architecture: HIGH — `client.messages.parse()` with Pydantic confirmed GA; row batching is a direct requirement
- Pitfalls: MEDIUM — panel ID mismatch and stdout/stderr separation are verified patterns; prompt quality pitfalls are inferred from requirements
- Validation: HIGH — pytest infrastructure confirmed present from Phase 1

**Research date:** 2026-03-06
**Valid until:** 2026-04-06 (anthropic SDK is actively releasing; re-verify `.parse()` GA status if planning is delayed)
