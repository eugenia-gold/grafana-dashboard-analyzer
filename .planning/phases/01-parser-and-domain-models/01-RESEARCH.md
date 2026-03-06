# Phase 1: Parser and Domain Models - Research

**Researched:** 2026-03-06
**Domain:** Python, Pydantic v2, Grafana Dashboard JSON
**Confidence:** HIGH

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Domain Model Format**
- Pydantic models throughout: DashboardModel, RowModel, PanelModel, QueryModel, ThresholdModel, VariableModel
- Fully nested typed objects — Panel has typed Query objects, Threshold objects, etc. (not raw dicts inside models)
- Lenient/permissive validation: missing optional fields default to None or [], extra fields ignored. Required for real-world Grafana JSON that varies across versions and plugins.
- All models frozen (immutable). Phase 2 creates new enriched objects rather than mutating parser output.

**Parser Module Structure**
- Two files: `models.py` (Pydantic classes) + `parser.py` (parsing logic). Clean separation so Phase 2 can import models without dragging in parser logic.
- Single entry point: `parse_dashboard(data: dict) -> DashboardModel`. File I/O stays in the CLI layer.
- Panels grouped by row in the output: `DashboardModel` has `rows: List[RowModel]`, each with `panels: List[PanelModel]`. Natural fit for Phase 2's row-level batching to Claude.
- pytest unit tests in `tests/test_parser.py` against sample dashboards. Verifiable against Phase 1 success criteria (zero crashes, zero dropped panels).

**Unsupported Panel Fallback**
- Unsupported panel types are included in output with `is_supported=False` and a message like `"Panel type 'piechart' is not supported"`. Phase 2 can render a placeholder block — nothing silently dropped.
- Explicit allowlist of supported types: `timeseries`, `stat`, `gauge`, `table`, `barchart`, `heatmap`, `graph` (legacy). Everything else triggers the unsupported flag.
- `type: "row"` panels define the RowModel structure but are not included in any panel list. `type: "text"` panels are dropped entirely.
- Parser is silent — no console output. Phase 2's Rich CLI handles any user-facing messages about unsupported panels.

**JSON Wrapper Format Handling**
- Auto-detect and unwrap: if top-level JSON has a `"dashboard"` key, unwrap automatically. Works with both bare dashboard JSON and Grafana API export format (`{"dashboard": {...}, "meta": {...}}`).
- Invalid JSON: catch `json.JSONDecodeError`, raise `ValueError("Invalid JSON: {filename}")` with original error context. Phase 2's CLI catches and renders a Rich error panel.
- `parse_dashboard(data: dict)` accepts an already-parsed dict only. File reading and JSON parsing live in the CLI layer, not the parser.

### Claude's Discretion
- Exact Pydantic field aliases for camelCase JSON keys (e.g., `gridPos` vs `grid_pos`)
- Whether QueryModel uses a `refId` field or just `expr` + `legend_format`
- Exact handling of panels with no EXIF-like metadata (e.g., panels with empty `targets: []`)

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| PARSE-01 | Parse modern Grafana JSON format (`panels[]` at root level, Grafana v5+) | Confirmed: modern format uses flat `panels[]` array with row panels inline |
| PARSE-02 | Parse legacy Grafana JSON format (`rows[].panels[]` nested structure) | Confirmed: pre-v5 format nests panels under `rows[]`; parser must handle both |
| PARSE-03 | Recurse into `row.panels[]` for collapsed rows | Confirmed: collapsed rows embed their child panels in the row object's own `panels` array |
| PARSE-04 | Extract dashboard metadata: title, description, tags, time range, refresh interval | Confirmed: all live at the top-level dashboard object |
| PARSE-05 | Extract template variables: name, type, query, datasource | Confirmed: `templating.list[]` array with those fields |
| PARSE-06 | Extract panel fields: title, type, description, gridPos, datasource | Confirmed: direct panel-level fields; `gridPos` is camelCase in JSON |
| PARSE-07 | Extract panel queries: expr, legendFormat, refId | Confirmed: in `targets[]` per panel; `legendFormat` is camelCase in JSON |
| PARSE-08 | Extract panel field config: thresholds (color + value), unit, min/max | Confirmed: `fieldConfig.defaults.thresholds.steps[{color, value}]`, `unit`, `min`, `max` |
| PARSE-09 | Normalize datasource field regardless of format | Confirmed: datasource can be a plain string or `{type, uid}` object; must normalize to string |
| PARSE-10 | Handle missing/optional fields gracefully | Confirmed: Pydantic `Optional[X] = None` and `List[X] = []` defaults cover all cases |
| PARSE-11 | Identify and skip `type: "row"` and `type: "text"` panels | Confirmed: rows become RowModel structure; text panels dropped entirely |
| PARSE-12 | Graceful fallback for unsupported panel types | Confirmed: `is_supported=False` flag + message string on PanelModel |
</phase_requirements>

---

## Summary

Phase 1 is a pure Python data-extraction phase with no external API calls. The work is: write Pydantic v2 frozen models in `models.py`, write parsing logic in `parser.py`, and cover everything with pytest tests. The domain complexity lives entirely in Grafana's inconsistent JSON structure across versions — not in the Python libraries, which are stable.

The single biggest parsing challenge is the dual-location of panels in the modern format: panels at the top level of `panels[]` and panels nested inside collapsed row objects (also in that same `panels[]`). The parser must walk the flat array, detect `type: "row"` entries, extract any panels nested within them, and assemble a `List[RowModel]` that groups all panels correctly.

The second challenge is Grafana's polymorphic datasource field — sometimes a plain string (`"Prometheus"`), sometimes an object (`{"type": "prometheus", "uid": "abc123"}`). A single `@field_validator` on the datasource field normalizes both to a string before validation completes.

**Primary recommendation:** Implement a two-pass strategy in `parser.py`: (1) detect format (modern flat vs legacy `rows[]`), (2) walk panels collecting rows and their child panels, building `RowModel` objects. Keep all normalization logic in `parser.py`; keep all type definitions purely in `models.py`.

---

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pydantic | 2.x (v2) | Domain model definitions, validation, immutability | Industry standard for typed Python data models; v2 is current major version |
| pytest | 7.x+ | Unit tests for parser correctness | Standard Python test framework |
| python-stdlib json | built-in | JSON parsing | No dependency needed; `json.loads()` for parsing |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| typing (Optional, List, Union) | stdlib | Type annotations for Pydantic fields | Every model field that can be missing |
| pydantic.alias_generators | included with pydantic v2 | Auto-generate camelCase aliases | Use `to_camel` alias_generator in model_config |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Pydantic frozen models | dataclasses.dataclass(frozen=True) | Pydantic provides free JSON parsing, validation, and coercion — dataclasses require manual parsing |
| pytest | unittest | pytest is simpler, less boilerplate, better output |

**Installation:**
```bash
pip install pydantic pytest
```

---

## Architecture Patterns

### Recommended Project Structure
```
dashboard_describer/
├── models.py          # Pydantic model classes only — no parsing logic
├── parser.py          # parse_dashboard() and all parsing helpers
tests/
├── test_parser.py     # pytest tests against fixture JSON files
sample_dashboards/     # Grafana JSON fixtures for tests (local, not committed yet)
```

### Pattern 1: Pydantic v2 Frozen Model with CamelCase Aliases

**What:** All models use `model_config = ConfigDict(frozen=True, extra="ignore", alias_generator=to_camel, populate_by_name=True)` so they can be constructed both from raw Grafana JSON (camelCase) and from Python code (snake_case).

**When to use:** Every model in `models.py`.

**Example:**
```python
# Source: https://docs.pydantic.dev/latest/concepts/models/
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from typing import Optional, List

class GridPos(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore", alias_generator=to_camel, populate_by_name=True)
    x: int = 0
    y: int = 0
    w: int = 12
    h: int = 9
```

### Pattern 2: field_validator for Datasource Normalization

**What:** Grafana's `datasource` field is either `"string"` or `{"type": "...", "uid": "..."}`. A `@field_validator` runs before Pydantic validation finalizes, normalizing the value to a plain string.

**When to use:** On any field that is polymorphic in the Grafana JSON.

**Example:**
```python
from pydantic import BaseModel, field_validator
from typing import Optional, Any

class PanelModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore", alias_generator=to_camel, populate_by_name=True)
    datasource: Optional[str] = None

    @field_validator("datasource", mode="before")
    @classmethod
    def normalize_datasource(cls, v: Any) -> Optional[str]:
        if isinstance(v, dict):
            return v.get("uid") or v.get("type")
        return v  # already str or None
```

### Pattern 3: Two-Pass Parser for Modern Grafana Format

**What:** Modern Grafana JSON (v5+) puts all panels — including row panels — in a single flat `panels[]` array at the root level. Collapsed rows have child panels embedded in the row object's own `panels` array and those children do NOT appear in the root array. Non-collapsed rows have children only in the root array (they follow the row panel sequentially).

**When to use:** `parse_dashboard()` implementation.

**Example (pseudocode — not exact implementation):**
```python
def _parse_panels_modern(raw_panels: list) -> list[RowModel]:
    rows: list[RowModel] = []
    current_row_panels: list[PanelModel] = []
    current_row_title = "Default"

    for p in raw_panels:
        if p.get("type") == "row":
            # Flush previous row
            if current_row_panels or rows:
                rows.append(RowModel(title=current_row_title, panels=current_row_panels))
            current_row_title = p.get("title", "")
            current_row_panels = []
            # Handle collapsed row — panels are nested inside this panel object
            if p.get("collapsed", False) and p.get("panels"):
                for nested in p["panels"]:
                    panel = _parse_panel(nested)
                    if panel is not None:
                        current_row_panels.append(panel)
        elif p.get("type") == "text":
            continue  # drop entirely
        else:
            panel = _parse_panel(p)
            if panel is not None:
                current_row_panels.append(panel)

    # Flush last row
    rows.append(RowModel(title=current_row_title, panels=current_row_panels))
    return rows
```

### Anti-Patterns to Avoid

- **Parsing inside models:** Do not put parsing logic or `@model_validator` transforms that read raw Grafana structure inside `models.py`. Keep models as pure type containers; all structural decisions live in `parser.py`.
- **Failing on missing fields:** Do not use required fields (no default) for anything Grafana might omit. Real dashboards skip many fields across Grafana versions — every non-identity field should be `Optional[X] = None` or `List[X] = []`.
- **Raising on unsupported panel types:** Do not raise or skip unsupported panels. Set `is_supported=False` and `unsupported_message="Panel type 'X' is not supported"` and include the panel in output.
- **Assuming datasource is always a string:** Must handle both string and `{type, uid}` object formats.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Type coercion and validation | Custom `__init__` with manual checks | Pydantic v2 BaseModel | Pydantic handles type coercion, nested model parsing, and validation error messages |
| JSON deserialization into nested objects | Manual dict traversal to build nested objects | `Model.model_validate(data)` | Pydantic recurses into nested model fields automatically |
| Frozen/immutable objects | `__setattr__` override | `ConfigDict(frozen=True)` | Built-in, hash-safe, raises on mutation |

**Key insight:** Pydantic's `model_validate()` with `by_alias=True` (or alias_generator) does the heavy lifting of mapping camelCase JSON keys to snake_case Python fields automatically. No custom mapping dictionaries needed.

---

## Common Pitfalls

### Pitfall 1: Collapsed Row Panels Silently Dropped

**What goes wrong:** Parser iterates root `panels[]`, finds a row panel, and ignores its `panels` property. All panels in collapsed rows are silently omitted from output.

**Why it happens:** When a row is collapsed in the Grafana UI, its child panels are moved out of the root `panels[]` array and into the row panel object's own `panels` array. They do not appear in the root array at all.

**How to avoid:** For every panel with `"type": "row"`, always check `panel.get("panels", [])` and parse those nested children.

**Warning signs:** Panel count in parser output is significantly less than panel count visible in the Grafana UI.

### Pitfall 2: Pydantic Alias Requires populate_by_name=True for Python-side Construction

**What goes wrong:** When alias_generator is set (e.g., `to_camel`), Pydantic by default only accepts the alias form. Creating models in Python test code using snake_case field names raises `ValidationError`.

**Why it happens:** Pydantic v2 enforces the alias as the only accepted key by default.

**How to avoid:** Always pair `alias_generator=to_camel` with `populate_by_name=True` in ConfigDict. This lets both `gridPos` (from JSON) and `grid_pos` (from Python) work.

### Pitfall 3: First Threshold Step Has value: null

**What goes wrong:** Threshold steps have `{"color": "green", "value": null}` for the base step. Pydantic field typed as `float` fails on `None`.

**Why it happens:** Grafana uses `null` to represent negative infinity for the base threshold.

**How to avoid:** Type threshold value as `Optional[float] = None`. Semantically, `null` means "everything below the next threshold."

### Pitfall 4: Legacy Format Uses rows[] Not panels[]

**What goes wrong:** Parser assumes root `panels[]` key. Legacy dashboards (pre-Grafana v5) use `rows[]` where each row has its own `panels[]`.

**Why it happens:** Grafana changed the schema in v5. Old exported dashboards still use the legacy structure.

**How to avoid:** Check for presence of `rows` key at root level. If present, treat as legacy format and iterate `rows[].panels[]` directly. If absent (or `panels` key present), use modern flat parsing.

### Pitfall 5: Empty targets Array on Text/Stat Panels

**What goes wrong:** `PanelModel.queries` contains no items. Code downstream assumes at least one query exists and crashes on index 0.

**Why it happens:** Many panel types (stat, gauge showing a calculated value, text panels) have no queries.

**How to avoid:** Default `queries: List[QueryModel] = []`. Downstream code must always check `if panel.queries` before accessing.

---

## Code Examples

Verified patterns from official sources:

### Base Model Configuration (all models)
```python
# Source: https://docs.pydantic.dev/latest/concepts/models/
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

class _Base(BaseModel):
    """Shared config for all dashboard models."""
    model_config = ConfigDict(
        frozen=True,
        extra="ignore",
        alias_generator=to_camel,
        populate_by_name=True,
    )
```

### ThresholdStep Model
```python
from typing import Optional

class ThresholdStep(_Base):
    color: str = "green"
    value: Optional[float] = None  # null = negative infinity (base step)

class Thresholds(_Base):
    mode: str = "absolute"
    steps: list[ThresholdStep] = []
```

### QueryModel
```python
class QueryModel(_Base):
    ref_id: str = "A"
    expr: Optional[str] = None           # PromQL expression
    legend_format: Optional[str] = None  # legendFormat in JSON (alias handles it)
    datasource: Optional[str] = None
```

### Datasource Normalization Validator
```python
# Source: https://docs.pydantic.dev/latest/concepts/validators/
from pydantic import field_validator
from typing import Any

@field_validator("datasource", mode="before")
@classmethod
def _normalize_datasource(cls, v: Any) -> Optional[str]:
    if isinstance(v, dict):
        # Prefer uid, fall back to type string
        return v.get("uid") or v.get("type") or None
    return v or None
```

### Wrapper Auto-Detection
```python
def parse_dashboard(data: dict) -> DashboardModel:
    # Auto-unwrap Grafana API export format
    if "dashboard" in data:
        data = data["dashboard"]
    return _build_dashboard_model(data)
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Pydantic v1 `@validator` decorator | Pydantic v2 `@field_validator` with `mode="before"` | Pydantic v2.0 (2023) | Different import path and decorator signature |
| Pydantic v1 `class Config:` inner class | Pydantic v2 `model_config = ConfigDict(...)` | Pydantic v2.0 (2023) | Inner Config class is deprecated but still works via compat shim |
| Pydantic v1 `.dict()` / `.json()` | Pydantic v2 `.model_dump()` / `.model_dump_json()` | Pydantic v2.0 (2023) | Old method names are deprecated |

**Deprecated/outdated:**
- `class Config:` inner class: replaced by `model_config = ConfigDict(...)` — still works in v2 for now but will be removed
- `@validator` decorator: replaced by `@field_validator` — generates deprecation warning in v2
- `.dict()` method: replaced by `.model_dump()` — generates deprecation warning in v2

---

## Open Questions

1. **Whether sample dashboards use the `{"dashboard": {...}}` wrapper format**
   - What we know: Auto-detection in `parse_dashboard()` handles both — this is no longer a blocker per STATE.md.
   - What's unclear: Which format the three sample Kubernetes dashboards actually use.
   - Recommendation: Add a test fixture with the wrapper format to cover PARSE-01/02 in both variants. The auto-detect logic should be tested with both formats.

2. **Legacy format (PARSE-02) in sample dashboards**
   - What we know: The three sample Kubernetes dashboards are all modern Grafana dashboards (k8s-views-global, k8s-views-pods, k8s-system-api-server) — likely all v5+ format.
   - What's unclear: Whether any sample dashboard actually uses the `rows[]` legacy structure.
   - Recommendation: Create a minimal synthetic legacy fixture in `tests/fixtures/` for PARSE-02 coverage; do not rely on the sample dashboards for this.

---

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 7.x+ |
| Config file | None — see Wave 0 |
| Quick run command | `pytest tests/test_parser.py -x -q` |
| Full suite command | `pytest tests/ -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PARSE-01 | Parse modern flat `panels[]` format | unit | `pytest tests/test_parser.py::test_parse_modern_format -x` | Wave 0 |
| PARSE-02 | Parse legacy `rows[].panels[]` format | unit | `pytest tests/test_parser.py::test_parse_legacy_format -x` | Wave 0 |
| PARSE-03 | Recurse into collapsed row panels | unit | `pytest tests/test_parser.py::test_collapsed_row_panels_not_dropped -x` | Wave 0 |
| PARSE-04 | Extract dashboard metadata | unit | `pytest tests/test_parser.py::test_dashboard_metadata -x` | Wave 0 |
| PARSE-05 | Extract template variables | unit | `pytest tests/test_parser.py::test_template_variables -x` | Wave 0 |
| PARSE-06 | Extract panel fields | unit | `pytest tests/test_parser.py::test_panel_fields -x` | Wave 0 |
| PARSE-07 | Extract panel queries | unit | `pytest tests/test_parser.py::test_panel_queries -x` | Wave 0 |
| PARSE-08 | Extract thresholds, unit, min/max | unit | `pytest tests/test_parser.py::test_panel_field_config -x` | Wave 0 |
| PARSE-09 | Normalize datasource string vs object | unit | `pytest tests/test_parser.py::test_datasource_normalization -x` | Wave 0 |
| PARSE-10 | Handle missing/optional fields without crash | unit | `pytest tests/test_parser.py::test_missing_optional_fields -x` | Wave 0 |
| PARSE-11 | Skip row and text panel types | unit | `pytest tests/test_parser.py::test_row_and_text_panel_skipped -x` | Wave 0 |
| PARSE-12 | Unsupported panel type gets is_supported=False | unit | `pytest tests/test_parser.py::test_unsupported_panel_type -x` | Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/test_parser.py -x -q`
- **Per wave merge:** `pytest tests/ -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_parser.py` — all 12 test functions above (Wave 0 creates this file)
- [ ] `tests/fixtures/modern_dashboard.json` — minimal modern-format fixture
- [ ] `tests/fixtures/legacy_dashboard.json` — minimal legacy-format fixture
- [ ] `tests/fixtures/collapsed_rows_dashboard.json` — fixture with collapsed rows
- [ ] `tests/fixtures/wrapper_dashboard.json` — fixture using `{"dashboard": {...}}` wrapper
- [ ] Framework install: `pip install pytest pydantic` if not already present

---

## Sources

### Primary (HIGH confidence)
- [Pydantic v2 Models docs](https://docs.pydantic.dev/latest/concepts/models/) — ConfigDict, frozen, extra, alias_generator, populate_by_name
- [Grafana Dashboard JSON Model](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/) — panels array structure, gridPos, templating
- [Grafana Configure Thresholds](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-thresholds/) — fieldConfig.defaults.thresholds schema

### Secondary (MEDIUM confidence)
- [GitHub grafana/grafana issue #20253](https://github.com/grafana/grafana/issues/20253) — confirms collapsed row panels are nested inside the row object's `panels` array and NOT in the root panels array
- [Grafana Community Forum: JSON model of row panel](https://community.grafana.com/t/json-model-of-row-panel/8778) — confirms `collapsed: true` + nested `panels[]` structure

### Tertiary (LOW confidence)
- None

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — Pydantic v2 and pytest are the clear choices; no ambiguity
- Architecture: HIGH — Grafana JSON structure confirmed via official docs and GitHub issues
- Pitfalls: HIGH — collapsed row behavior confirmed via GitHub issue tracker; Pydantic alias behavior confirmed via official docs

**Research date:** 2026-03-06
**Valid until:** 2026-09-06 (Grafana JSON schema changes slowly; Pydantic v2 is stable)
