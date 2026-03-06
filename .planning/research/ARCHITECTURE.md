# Architecture Research

**Domain:** Python CLI tool — JSON parser + AI API + markdown renderer
**Researched:** 2026-03-06
**Confidence:** HIGH

## Standard Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────┐
│                        CLI Layer                              │
│  ┌───────────────────────────────────────────────────────┐   │
│  │  cli.py  (click entry point + rich progress)          │   │
│  └───────────────────────┬───────────────────────────────┘   │
└──────────────────────────┼───────────────────────────────────┘
                           │ DashboardData (dataclass)
┌──────────────────────────▼───────────────────────────────────┐
│                      Parser Layer                             │
│  ┌───────────────────────────────────────────────────────┐   │
│  │  parser.py  (JSON → DashboardData)                    │   │
│  │  - Normalizes rows[] vs panels[] formats              │   │
│  │  - Extracts nested panels from collapsed rows         │   │
│  │  - Extracts: panels, targets, thresholds, variables   │   │
│  └───────────────────────┬───────────────────────────────┘   │
└──────────────────────────┼───────────────────────────────────┘
                           │ List[PanelBatch]
┌──────────────────────────▼───────────────────────────────────┐
│                       AI Layer                                │
│  ┌───────────────────────────────────────────────────────┐   │
│  │  describer.py  (PanelBatch → DescriptionResult)       │   │
│  │  - Batches panels by row (3-8 per call)               │   │
│  │  - Calls Claude API with structured output            │   │
│  │  - Handles overview + incident cheatsheet calls       │   │
│  └───────────────────────┬───────────────────────────────┘   │
└──────────────────────────┼───────────────────────────────────┘
                           │ GuideData (assembled)
┌──────────────────────────▼───────────────────────────────────┐
│                     Renderer Layer                            │
│  ┌───────────────────────────────────────────────────────┐   │
│  │  renderer.py  (GuideData → markdown string)           │   │
│  │  - Assembles header, variables table, panel sections  │   │
│  │  - Renders "How Panels Relate" and incident cheatsheet│   │
│  └───────────────────────┬───────────────────────────────┘   │
└──────────────────────────┼───────────────────────────────────┘
                           │ str (markdown)
                    stdout or file
```

### Component Responsibilities

| Component | Responsibility | Owns |
|-----------|----------------|------|
| `cli.py` | Entry point, argument handling, progress display | Click commands, Rich console, orchestration |
| `parser.py` | JSON ingestion and normalization | All Grafana format logic; produces clean domain objects |
| `describer.py` | Claude API interaction and batching | All API calls, retry, structured output validation |
| `renderer.py` | Markdown assembly | All output formatting logic — no API calls, no parsing |
| `models.py` | Shared dataclasses | Contracts between layers; prevents coupling |

## Recommended Project Structure

```
dashboard-describer/
├── dashboard_describer/
│   ├── __init__.py
│   ├── cli.py            # Click entry point, Rich progress
│   ├── parser.py         # Grafana JSON → domain objects
│   ├── describer.py      # Claude API calls and batching
│   ├── renderer.py       # Markdown assembly
│   └── models.py         # Shared dataclasses (DashboardData, Panel, etc.)
├── samples/
│   ├── dashboards/       # 3 Kubernetes community JSON files
│   └── output/           # Pre-generated .md files (viewable without API key)
├── tests/
│   ├── test_parser.py
│   ├── test_describer.py
│   └── test_renderer.py
├── pyproject.toml
└── README.md
```

### Structure Rationale

- **`models.py` as shared contract:** Prevents layers from importing each other. Parser populates models; describer reads them; renderer reads them. No circular dependencies.
- **`samples/` at root level:** Critical for portfolio — reviewers open the repo and find pre-generated output immediately.
- **Flat `dashboard_describer/` package:** Only 4 source files. No subpackages. The tool is small; layers don't need directories, only modules.

## Architectural Patterns

### Pattern 1: Pipeline with Shared Domain Objects

**What:** Data flows linearly through stages. Each stage transforms a typed input into a typed output. No stage calls back to a prior stage.

**When to use:** Batch transformation tools where execution is one-shot and stateless. Ideal here because the tool reads a file, transforms it, writes output, and exits.

**Trade-offs:** Simple to test, simple to reason about. No shared state or event bus needed. Becomes awkward only if stages need to communicate bidirectionally (they don't here).

**Example:**
```python
# cli.py — orchestrates the pipeline
dashboard_data = parser.parse(json_path)           # JSON → DashboardData
guide_data = describer.describe(dashboard_data)    # DashboardData → GuideData
markdown = renderer.render(guide_data)             # GuideData → str
```

### Pattern 2: Dataclass Contracts Between Layers

**What:** `models.py` defines all shared data structures as Python dataclasses. Layers import from `models` only — never from each other.

**When to use:** Any multi-layer pipeline where you want layers independently testable. A parser test can create a `DashboardData` directly without invoking the real parser.

**Trade-offs:** Requires upfront design of models before implementing layers. Worth it: prevents the anti-pattern of passing raw dicts between stages.

**Example:**
```python
# models.py
@dataclass
class Panel:
    id: int
    title: str
    panel_type: str
    description: str
    targets: list[str]      # PromQL/LogQL expressions
    thresholds: list[dict]
    row_title: str | None

@dataclass
class DashboardData:
    title: str
    uid: str
    panels: list[Panel]
    variables: list[dict]
    rows: list[str]         # ordered row titles for batching
```

### Pattern 3: Structured Output via Claude API Beta

**What:** Use `anthropic-beta: structured-outputs-2025-11-13` with a Pydantic model as `response_model` so Claude is constrained to return valid JSON matching your schema. Available in Python SDK via `client.beta.messages.parse()`.

**When to use:** Anytime you need to map Claude's response back to specific panels reliably. Generic text parsing is fragile — structured output is now the correct approach.

**Trade-offs:** Beta feature; requires `claude-sonnet-4-20250514` or compatible model. Eliminates all custom JSON extraction logic. Tradeoff is beta API stability, but risk is low for a portfolio project.

**Example:**
```python
# models.py (Pydantic for API response, dataclasses for internal)
class PanelDescription(BaseModel):
    panel_id: int
    what_it_shows: str
    when_to_worry: str
    thresholds_explained: str

class BatchDescriptionResponse(BaseModel):
    panels: list[PanelDescription]
    how_panels_relate: str   # row-level relationship summary

# describer.py
response = client.beta.messages.parse(
    model="claude-sonnet-4-20250514",
    messages=[{"role": "user", "content": prompt}],
    response_model=BatchDescriptionResponse,
)
```

## Data Flow

### Primary Flow (Single Dashboard File)

```
User: dashboard-describer describe k8s-views-global.json

cli.py
  → reads file path, initialises Rich console + progress bar
  → calls parser.parse(path)

parser.py
  → loads JSON
  → detects schema: rows[] (legacy) or panels[] (modern)
  → CRITICAL: handles Grafana row duality —
      collapsed rows: panels nested in row.panels[]
      expanded rows: panels at top level, row panel has empty panels[]
  → extracts all panels into flat list with row_title attached
  → returns DashboardData

cli.py
  → calls describer.describe(dashboard_data, progress_callback)

describer.py
  → groups panels by row_title → list[PanelBatch]
  → for each batch: builds prompt with panel titles/queries/thresholds
  → calls Claude API (structured output) → BatchDescriptionResponse
  → makes 1 extra call for overview paragraph
  → makes 1 extra call for incident quick reference
  → assembles GuideData

cli.py
  → calls renderer.render(guide_data)

renderer.py
  → assembles markdown sections in order:
      Header (title, uid, panel count, generated timestamp)
      Variables table
      Panels by row (description cards)
      How Panels Relate (per-row summaries from describer)
      Incident Quick Reference (cheatsheet)
  → returns markdown string

cli.py
  → writes to stdout or file
  → prints Rich summary (N panels documented, N API calls, elapsed)
```

### Grafana Row/Panel Duality (Parser Critical Logic)

```
Raw JSON panels[] (mixed):

  { type: "row", title: "CPU", collapsed: false, panels: [] }   ← expanded
  { type: "timeseries", title: "CPU Usage", ... }               ← belongs to row above
  { type: "row", title: "Memory", collapsed: true,
    panels: [ { type: "gauge", title: "Mem Used" } ] }          ← collapsed, panels nested

Parser normalisation algorithm:
  current_row = None
  for each item in panels[]:
    if item.type == "row":
      current_row = item.title
      if item.collapsed:
        for nested in item.panels[]:
          yield Panel(..., row_title=current_row)
    else:
      yield Panel(..., row_title=current_row)
```

## Build Order

Build in dependency order — each layer depends only on the layer below it.

| Step | What to Build | Depends On | Why This Order |
|------|--------------|------------|---------------|
| 1 | `models.py` | Nothing | All other layers import it. Design contracts first. |
| 2 | `parser.py` | `models.py` | Can be fully tested with fixture JSON files. No API key needed. |
| 3 | `renderer.py` | `models.py` | Can be tested with hand-crafted `GuideData` objects. No API key needed. |
| 4 | `describer.py` | `models.py` | Requires API key. Build after parser/renderer are verified. |
| 5 | `cli.py` | All of above | Integration point. Write last to wire the pipeline. |
| 6 | Sample output | Full pipeline | Run against real dashboards, commit pre-generated output. |

Rationale for building renderer before describer: the renderer has zero external dependencies and lets you validate markdown structure before any API credits are spent. You can inject fake `GuideData` to iterate on output formatting independently.

## Anti-Patterns

### Anti-Pattern 1: Passing Raw Dicts Between Layers

**What people do:** `parser.py` returns the raw parsed JSON dict; `describer.py` does `panel["title"]` everywhere.

**Why it's wrong:** Dict keys are untyped. Refactoring or schema changes break silently at runtime. Tests can't catch typos until execution.

**Do this instead:** Dataclasses in `models.py`. Parser creates typed objects. All downstream code uses attribute access.

### Anti-Pattern 2: One API Call Per Panel

**What people do:** Loop over panels, call Claude once per panel for a 20-panel dashboard = 20 API calls.

**Why it's wrong:** 4-5x cost, much slower, and Claude loses context about how panels in the same row relate to each other. The "How Panels Relate" section becomes impossible to generate.

**Do this instead:** Batch by row (3-8 panels per call). One call per row section, one overview call, one incident cheatsheet call. Target 4-6 total calls for a 20-panel dashboard.

### Anti-Pattern 3: Treating Renderer as Output Logic Embedded in Describer

**What people do:** `describer.py` builds the final markdown string as it accumulates API responses.

**Why it's wrong:** Couples AI logic with formatting. Can't change markdown structure without touching API code. Can't unit-test formatting without API calls.

**Do this instead:** Describer produces `GuideData` (structured). Renderer converts `GuideData` to markdown. Each is independently testable.

### Anti-Pattern 4: Ignoring Grafana Row Duality

**What people do:** Iterate `panels[]`, skip items where `type == "row"`, process all others.

**Why it's wrong:** Collapsed rows move their panels into `row.panels[]` — they disappear from the top-level array. A dashboard with all rows collapsed will parse as having zero panels.

**Do this instead:** Implement the normalisation algorithm above. Detect `collapsed: true`, recurse into `row.panels[]`. Attach `row_title` to every panel regardless of how it was found.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Claude API (`claude-sonnet-4-20250514`) | Synchronous HTTP via `anthropic` Python SDK | Use `client.beta.messages.parse()` with Pydantic response model for structured output. Requires `anthropic-beta: structured-outputs-2025-11-13` header. |
| Filesystem | Direct `open()` / `pathlib.Path` | No abstraction needed. Stateless tool. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| `cli.py` → `parser.py` | Direct function call, returns `DashboardData` | `cli.py` owns file path resolution |
| `cli.py` → `describer.py` | Direct function call, passes `DashboardData`, returns `GuideData` | Progress callback injected by CLI so Rich progress bar updates during API calls |
| `cli.py` → `renderer.py` | Direct function call, returns `str` | Renderer is pure; CLI decides stdout vs file write |
| All layers → `models.py` | Import only | `models.py` never imports from other layers |

## Scaling Considerations

This is a stateless CLI batch tool. "Scaling" means handling larger/more complex dashboards, not user concurrency.

| Concern | Approach |
|---------|----------|
| Dashboard with 50+ panels | Batching by row naturally limits per-call panel count. No change needed. |
| Very large row (10+ panels) | Add max-batch-size guard (split row batch at 8 panels). |
| Rate limiting from Anthropic | Add exponential backoff with `tenacity` if needed. Out of scope for MVP. |
| Multiple dashboards in directory mode | Process sequentially. No parallelism needed for portfolio scope. |

## Sources

- [Grafana Dashboard JSON Model — Official Docs](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/)
- [Grafana GitHub Issue #20253 — Row panel nesting duality (collapsed vs expanded)](https://github.com/grafana/grafana/issues/20253) — MEDIUM confidence (issue closed 2021, behaviour confirmed as intentional design compromise)
- [Anthropic Structured Outputs — Official Docs](https://platform.claude.ai/docs/en/build-with-claude/structured-outputs) — HIGH confidence
- [Anthropic Structured Outputs — Towards Data Science hands-on guide](https://towardsdatascience.com/hands-on-with-anthropics-new-structured-output-capabilities/)
- [Click Official Docs — Real Python guide](https://realpython.com/python-click/) — HIGH confidence
- [Python CLI project structure 2025 — Dagster blog](https://dagster.io/blog/python-project-best-practices) — MEDIUM confidence

---
*Architecture research for: Python CLI — Grafana dashboard describer*
*Researched: 2026-03-06*
