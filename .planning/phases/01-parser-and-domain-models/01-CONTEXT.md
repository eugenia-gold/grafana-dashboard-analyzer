# Phase 1: Parser and Domain Models - Context

**Gathered:** 2026-03-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Reliable extraction of all panel data from any Grafana dashboard JSON into structured Pydantic models that every downstream layer can consume. This phase produces the data layer only — no AI calls, no rendering, no CLI output.

</domain>

<decisions>
## Implementation Decisions

### Domain Model Format
- Pydantic models throughout: DashboardModel, RowModel, PanelModel, QueryModel, ThresholdModel, VariableModel
- Fully nested typed objects — Panel has typed Query objects, Threshold objects, etc. (not raw dicts inside models)
- Lenient/permissive validation: missing optional fields default to None or [], extra fields ignored. Required for real-world Grafana JSON that varies across versions and plugins.
- All models frozen (immutable). Phase 2 creates new enriched objects rather than mutating parser output.

### Parser Module Structure
- Two files: `models.py` (Pydantic classes) + `parser.py` (parsing logic). Clean separation so Phase 2 can import models without dragging in parser logic.
- Single entry point: `parse_dashboard(data: dict) -> DashboardModel`. File I/O stays in the CLI layer.
- Panels grouped by row in the output: `DashboardModel` has `rows: List[RowModel]`, each with `panels: List[PanelModel]`. Natural fit for Phase 2's row-level batching to Claude.
- pytest unit tests in `tests/test_parser.py` against sample dashboards. Verifiable against Phase 1 success criteria (zero crashes, zero dropped panels).

### Unsupported Panel Fallback
- Unsupported panel types are included in output with `is_supported=False` and a message like `"Panel type 'piechart' is not supported"`. Phase 2 can render a placeholder block — nothing silently dropped.
- Explicit allowlist of supported types: `timeseries`, `stat`, `gauge`, `table`, `barchart`, `heatmap`, `graph` (legacy). Everything else triggers the unsupported flag.
- `type: "row"` panels define the RowModel structure but are not included in any panel list. `type: "text"` panels are dropped entirely.
- Parser is silent — no console output. Phase 2's Rich CLI handles any user-facing messages about unsupported panels.

### JSON Wrapper Format Handling
- Auto-detect and unwrap: if top-level JSON has a `"dashboard"` key, unwrap automatically. Works with both bare dashboard JSON and Grafana API export format (`{"dashboard": {...}, "meta": {...}}`).
- Invalid JSON: catch `json.JSONDecodeError`, raise `ValueError("Invalid JSON: {filename}")` with original error context. Phase 2's CLI catches and renders a Rich error panel.
- `parse_dashboard(data: dict)` accepts an already-parsed dict only. File reading and JSON parsing live in the CLI layer, not the parser.

### Claude's Discretion
- Exact Pydantic field aliases for camelCase JSON keys (e.g., `gridPos` vs `grid_pos`)
- Whether QueryModel uses a `refId` field or just `expr` + `legend_format`
- Exact handling of panels with no EXIF-like metadata (e.g., panels with empty `targets: []`)

</decisions>

<specifics>
## Specific Ideas

- The `parse_dashboard` function should unwrap the `{"dashboard": {...}}` envelope before doing anything else — one clean step at the top of the function.
- STATE.md flagged: confirm whether sample dashboards use the wrapper format during Phase 1 testing — the auto-detect handles both cases so this is no longer a blocker.

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project, no existing code.

### Established Patterns
- None yet — this phase establishes the patterns.

### Integration Points
- `models.py`: DashboardModel is the contract between Phase 1 and Phase 2. Phase 2 imports and depends on this.
- `parser.py`: `parse_dashboard(data: dict)` is called by Phase 2's CLI after reading and JSON-parsing the file.
- `tests/test_parser.py`: Tests run against `sample_dashboards/` (added in Phase 3 but needed for Phase 1 testing — can be a local directory not yet in repo).

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 01-parser-and-domain-models*
*Context gathered: 2026-03-06*
