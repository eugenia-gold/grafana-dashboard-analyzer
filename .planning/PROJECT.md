# Grafana Dashboard Description Generator

## What This Is

A portfolio project for a PM (AI) role at Grafana Labs demonstrating a key product gap: Grafana dashboards are powerful but opaque to newcomers. This CLI tool reads any Grafana dashboard JSON and generates a structured markdown "Dashboard Guide" explaining every panel, its queries, thresholds, and operational significance. It's the reverse of Grafana Assistant's dashboard creation: instead of natural language → dashboard, it's dashboard → natural language documentation.

Shipped as a well-scoped demo using real Kubernetes community dashboards, clean Python code, a strong README with product framing, and pre-generated sample output so reviewers can evaluate quality without running anything.

## Core Value

A new SRE can read the generated guide on day 1 and understand what every panel monitors and when to worry — no PromQL knowledge required.

## Requirements

### Validated

- ✓ Parse Grafana dashboard JSON (both legacy rows[] and modern panels[] formats) — v1.0
- ✓ Extract panels, queries (PromQL/LogQL), thresholds, variables, metadata — v1.0
- ✓ Handle nested panels in collapsed rows — v1.0
- ✓ Batch panels by row/section for Claude API calls (3-8 panels per call) — v1.0
- ✓ Generate "what it shows", "when to worry", and "thresholds explained" per panel — v1.0
- ✓ Render structured markdown guide: header, variables table, panels by row, relationships, incident quick reference — v1.0
- ✓ CLI entry point with click: single file, directory, and stdout/file output modes — v1.0
- ✓ Rich terminal progress output with panel counts, row processing, and summary — v1.0
- ✓ Include 3 sample Kubernetes dashboards in repo — v1.0
- ✓ Include pre-generated sample output (k8s-views-global-guide.md) — viewable without API key — v1.0
- ✓ README with product story, demo output, how it works, product learnings — v1.0
- ✓ Handle missing fields gracefully (no thresholds, empty targets, empty descriptions) — v1.0
- ✓ Graceful fallback for unsupported panel types — v1.0

### Active

(Next milestone to be defined — see /gsd:new-milestone)

### Out of Scope

- Web UI — CLI only, per spec
- Grafana instance/API integration — works from exported JSON files only
- Database or caching — stateless batch tool
- PDF generation — markdown only
- Interactive features — batch document generator
- Exotic plugin panel support — graceful fallback message for unsupported types

## Context

**v1.0 shipped 2026-03-06.** Tool is complete and portfolio-ready.

Codebase: ~1,287 Python LOC across `dashboard_describer/` (models.py, parser.py, ai_client.py, renderer.py) and `describe.py` CLI. Tests: 26 tests covering all 36 requirements, 100% passing.

Sample dashboards from the dotdc/grafana-dashboards-kubernetes community repo — real production dashboards used by thousands of Grafana users. Pre-generated output at `output/k8s-views-global-guide.md` (25 panels, 7 API calls, generated 2026-03-06).

Known tech debt from v1.0:
- Single-file output mode missing `mkdir(parents=True, exist_ok=True)` for new output directories (CLI-02 robustness gap)
- `unsupported_message` field parsed but never surfaced in rendered output
- `PanelModel.id` is `Optional[int]` — null-ID panels produce graceful `-` fallback but no AI description

## Constraints

- **Tech stack**: Python 3.11+, Anthropic Claude API (claude-sonnet-4-6), click, rich — no deviations
- **No Grafana instance needed**: Tool works entirely from exported JSON files
- **API efficiency**: Aim for 4-6 total API calls for a 20-panel dashboard (batch by row, plus overview and incident cheatsheet calls)
- **Output quality bar**: Descriptions must be genuinely useful to a new hire — generic panel summaries are a failure

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Batch panels by row (not one per call) | Reduces API calls and gives AI context about related panels — enables "How Panels Relate" section | ✓ Good — 25-panel dashboard uses 7 calls; "How Panels Relate" is highest-value section |
| JSON output format from Claude (Pydantic schemas) | Structured responses allow reliable parsing and slotting descriptions back to correct panels | ✓ Good — GA path (messages.parse) with beta fallback; zero panel ID mismatches in production |
| Pre-generated sample output in repo | Reviewers can evaluate quality without API key — critical for portfolio credibility | ✓ Good — output/k8s-views-global-guide.md committed; README demo snippet uses real output |
| CLI-only, no web UI | Keeps scope tight, matches stated constraints, right tool for the job | ✓ Good — clean single-responsibility tool |
| TYPE_CHECKING guard for renderer→ai_client import | Avoids circular imports at runtime while preserving static type safety | ✓ Good — pattern established for future modules |
| Console(stderr=True) at module level in describe.py | Routes all Rich output to stderr; markdown output to stdout — separation enables piping | ✓ Good — test_progress_on_stderr and test_stdout_output both pass |
| Frozen Pydantic v2 models | Immutability guarantee for domain layer; raises ValidationError not TypeError | ✓ Good — accepted as equivalent; no downstream issues |

---
*Last updated: 2026-03-06 after v1.0 milestone*
