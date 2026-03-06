# Project Research Summary

**Project:** dashboard-describer — Grafana Dashboard Documentation Generator
**Domain:** Python CLI tool — JSON parsing, AI API client, terminal output, markdown generation
**Researched:** 2026-03-06
**Confidence:** HIGH

## Executive Summary

This project is a stateless Python CLI tool that reads a Grafana dashboard JSON export and produces a structured, SRE-oriented markdown documentation guide via Claude AI. Research confirms this is an uncontested product niche: no existing tool (Grafana Assistant, PromLens, or generic AI doc tools) produces portable, structured, threshold-aware documentation from a JSON export without a live Grafana instance. The core technical stack is largely prescribed by the project spec (Python 3.11, click, rich, anthropic SDK) with well-documented patterns for each component. The architecture is a four-layer linear pipeline — parser → describer → renderer — with typed domain objects as contracts between layers.

The recommended approach is to build in strict dependency order: domain models first, then parser, then renderer, then the Claude API integration, with the CLI wiring everything last. This order allows 60–70% of the codebase to be written and tested without spending any API credits. Row-level batching (3–8 panels per API call) is the central design decision that simultaneously controls cost, enables cross-panel relational insight, and maps cleanly to how SREs actually use Grafana dashboards.

The primary risks are: (1) Grafana's row-panel duality silently dropping panels if the parser only walks the top-level `panels[]` array, (2) Claude returning mismatched or missing panel IDs without schema-enforced structured outputs, and (3) the pre-generated sample output being the most visible artifact for portfolio reviewers — low-quality AI descriptions damage the portfolio even if the code is sound. All three risks have clear mitigations documented in research.

## Key Findings

### Recommended Stack

The stack is well-defined. Python 3.11+ with uv for package management, click for CLI, rich for terminal output, and the anthropic SDK for Claude API access. Pydantic v2 is the right choice for modeling Grafana JSON (handles messy optional fields via `extra='ignore'`) and for constraining Claude's structured output responses. Tenacity provides exponential backoff for API rate limits. Ruff handles both linting and formatting.

**Core technologies:**
- Python 3.11+: runtime — prescribed by project; 3.11 delivers 10–60% speed improvements over 3.10
- anthropic >=0.84.0: Claude API client — official SDK; use `client.beta.messages.parse()` with Pydantic for structured outputs
- click >=8.1.0: CLI framework — prescribed; decorator-based API keeps entry points readable
- rich >=14.0.0: terminal output — prescribed; Progress, Panel, Table, Markdown cover all use cases
- pydantic >=2.9.0: schema modeling and API response validation — handles optional Grafana fields gracefully
- tenacity >=9.0.0: retry logic — handles 429/529 errors from Anthropic without custom retry loops
- uv: package management — 2025/2026 standard; replaces pip+venv+setuptools

**Do not use:** langchain, typer, argparse, requests, openai SDK, pydantic v1, setuptools.

### Expected Features

The feature research identifies a clear MVP scope with no ambiguity about what constitutes the portfolio-complete v1.

**Must have (table stakes):**
- JSON parser handling both `rows[]` (legacy) and `panels[]` (modern) formats, including collapsed rows
- Per-panel "what it shows," "when to worry," and threshold explanations — must be operationally specific, not generic
- Variables/template variables documented in table format
- Markdown output organized by row structure — not a flat panel list
- CLI with `--output` flag, `--help`, graceful error messages
- Graceful fallback for missing fields and unsupported panel types
- Pre-generated sample output committed to repo — highest-leverage credibility signal for reviewers without API keys
- README with product story and "Product Learnings" section

**Should have (differentiators):**
- "How Panels Relate" per row — the key gap vs. Grafana Assistant; enabled directly by row-level batching
- Incident quick-reference cheatsheet — single-page summary for SREs during an incident
- Rich terminal progress with row-level status — signals production quality
- Row-structured markdown output preserving operational grouping

**Defer (v2+):**
- Directory mode for processing multiple dashboards
- Grafana HTTP API integration
- Dashboard diff documentation
- Additional output formats (PDF, Confluence)
- Interactive/chat interface

### Architecture Approach

The architecture is a four-stage linear pipeline with no bidirectional dependencies. All shared data structures are defined in `models.py` and imported by other layers — no layer imports from a sibling layer. This makes each layer independently testable. The CLI owns orchestration and progress display; the parser owns all Grafana format logic; the describer owns all API calls and batching; the renderer owns all markdown formatting with zero API or parsing logic.

**Major components:**
1. `models.py` — shared dataclasses (Panel, DashboardData, GuideData); the contract between layers; import source for all other modules
2. `parser.py` — Grafana JSON to DashboardData; normalizes rows[] vs panels[], handles collapsed row duality, extracts panels/targets/thresholds/variables
3. `describer.py` — DashboardData to GuideData; groups panels by row, calls Claude with structured Pydantic schema, handles overview + cheatsheet calls, applies tenacity retry
4. `renderer.py` — GuideData to markdown string; assembles header, variables table, panel cards, "How Panels Relate," incident cheatsheet; pure function, no external calls
5. `cli.py` — entry point, argument handling, Rich progress display, orchestrates the pipeline; written last

**Build order:** models → parser → renderer → describer → cli → sample output. This order minimizes API spend during development.

### Critical Pitfalls

1. **Collapsed row panel nesting** — Grafana moves panels into `row.panels[]` when a row is collapsed; a parser that only iterates top-level `panels[]` silently drops those panels. Avoid with a recursive walker that checks `type == "row"` and recurses into `item.panels` when `collapsed: true`.

2. **Claude returning mismatched panel IDs** — without schema-enforced structured outputs, Claude may re-index panels, drop entries, or use string keys instead of integer IDs. Use `client.beta.messages.parse()` with a Pydantic `BatchDescriptionResponse` model; validate that response panel IDs match request panel IDs and log warnings for any gaps.

3. **Generic AI descriptions that fail the quality bar** — the system prompt must define the audience ("SRE with no PromQL knowledge"), require operational specificity ("what does a normal vs. alarming value look like"), and instruct Claude to reason from the `expr` field, not just the panel title. Descriptions that don't mention a metric name, threshold value, or action are failures.

4. **Missing fields cause KeyError crashes on real dashboards** — Grafana schemas vary by version; `datasource` is a string in pre-v8 dashboards and an object in v8+; `targets[].expr` is Prometheus-specific; `thresholds` is optional. Use `.get()` everywhere and write a `safe_extract_queries()` normalizer tested against at least three real community dashboards.

5. **API call count blowup on dashboards without row structure** — "one call per row" assumes rows exist and have 3–8 panels. Implement adaptive batching: merge rows with fewer than 3 panels, split rows with more than 10, and group by `gridPos.y` proximity for flat dashboards.

## Implications for Roadmap

Based on research, the dependency structure and pitfall-to-phase mapping align cleanly with a three-phase build.

### Phase 1: Foundation — Domain Models and Parser

**Rationale:** Every downstream component consumes parser output. The two-format problem (legacy `rows[]` vs. modern `panels[]`) and collapsed row duality must be solved before any other work is meaningful. Models must be defined first because all layers import them.
**Delivers:** A reliable, tested `models.py` and `parser.py` that produce correct `DashboardData` from any real Grafana dashboard JSON.
**Addresses features:** JSON parser (both formats + nested rows), panel extraction (type, title, targets, thresholds, variables), graceful fallback for missing fields.
**Avoids pitfalls:** Collapsed row nesting (Pitfall 1), missing fields / KeyError crashes (Pitfall 4), Grafana datasource string-vs-object format (integration gotcha).
**Testing:** Pure unit tests against fixture JSON files — no API key required.

### Phase 2: AI Integration and CLI

**Rationale:** With a verified parser, the Claude integration can be built against real `DashboardData` objects. The renderer can be built before the describer (no API key needed), letting output formatting be iterated cheaply. CLI wires everything last.
**Delivers:** Full pipeline from JSON input to markdown output; working CLI with proper error handling and Rich progress.
**Addresses features:** Row-level batching, structured Claude responses, per-panel descriptions (what/when/thresholds), "How Panels Relate," incident quick-reference, CLI flags, Rich progress, graceful error messages.
**Uses:** anthropic SDK (structured outputs), pydantic (response schema), tenacity (retry), click (CLI), rich (progress + errors).
**Implements:** `renderer.py` (built first, tested with fake GuideData), then `describer.py`, then `cli.py`.
**Avoids pitfalls:** Panel ID mismatch (Pitfall 2), generic descriptions (Pitfall 3), API call blowup (Pitfall 5), opaque CLI errors (Pitfall 7).

### Phase 3: Quality, Sample Output, and Portfolio Artifacts

**Rationale:** Sample output is the primary evaluation surface for portfolio reviewers. It must be treated as a release gate, not a final step. The README's product framing and "Product Learnings" section are as important as the code for a PM portfolio piece.
**Delivers:** Pre-generated sample output from real Kubernetes community dashboards; polished README with product story and design decision documentation; "looks done but is done" checklist verified.
**Addresses features:** Pre-generated sample output (committed to repo), README with product framing, Product Learnings section.
**Avoids pitfalls:** Low-quality sample output (Pitfall 6), weak portfolio framing.
**Verification:** Read the full generated guide as an SRE would. Every panel description must mention a specific metric name or threshold value. Regenerate with prompt refinements until quality bar is met.

### Phase Ordering Rationale

- Phase 1 before Phase 2: parser is a hard dependency for the AI layer; defining models first enables both to be built independently.
- Renderer before describer within Phase 2: renderer has zero external dependencies; markdown structure can be validated with handcrafted GuideData before spending any API credits.
- Phase 3 after Phase 2: sample output requires a production-quality pipeline; generating it early produces mediocre output and requires regeneration.
- Variables table and incident cheatsheet grouped into Phase 2: both depend on the parser and Claude integration being in place; neither justifies a separate phase.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 2 (Prompt engineering):** The exact system prompt structure for SRE-quality descriptions is empirical. Budget 2–3 refinement cycles against real dashboards. Research the Anthropic structured outputs beta API carefully — model version compatibility for `claude-sonnet-4-20250514` is flagged as a potential issue (STACK.md note: the structured-outputs-2025-11-13 beta header may require a newer model; fall back to prompt-based JSON enforcement if needed).
- **Phase 2 (Adaptive batching):** The heuristic for merging small rows and splitting large rows needs validation against the actual dotdc Kubernetes community dashboards. The exact thresholds (< 3 merge, > 8 split) may need tuning.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Parser):** Grafana JSON structure is fully documented. The collapsed row duality is a known, documented behavior. Implementation is deterministic; no ambiguity in approach.
- **Phase 3 (README and sample output):** No research needed — this is execution and quality review.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Core stack is prescribed by PROJECT.md; library versions verified against PyPI as of Feb 2026. One medium-confidence item: structured-outputs-2025-11-13 beta header model compatibility — fall back to prompt-based JSON enforcement if needed. |
| Features | HIGH | Table stakes and differentiators are well-defined. Competitor landscape is thin (Grafana Assistant requires live instance, no persistent output), so the niche is clear. Differentiator confidence is based on gap analysis, not direct user research. |
| Architecture | HIGH | Four-layer pipeline pattern is standard for batch CLI tools. Grafana row-panel duality is confirmed via official GitHub issue. Build order is clearly supported by layer dependencies. |
| Pitfalls | HIGH (Grafana), MEDIUM (Claude API) | Grafana JSON pitfalls are confirmed from official docs and GitHub issues. Claude response reliability pitfalls are based on general LLM behavior patterns and Anthropic documentation — the structured outputs beta header is the recommended mitigation but is a beta feature. |

**Overall confidence:** HIGH

### Gaps to Address

- **Structured outputs beta model compatibility:** STACK.md and ARCHITECTURE.md flag that `anthropic-beta: structured-outputs-2025-11-13` requires `claude-sonnet-4-5` or newer, but the project targets `claude-sonnet-4-20250514`. Validate at implementation time whether `client.beta.messages.parse()` works with this model; if not, use explicit JSON schema instructions in the system prompt + Pydantic validation of the parsed response.
- **Adaptive batching thresholds:** The "< 3 panels: merge row" and "> 8 panels: split row" heuristics are informed guesses. Validate against the three Kubernetes community dashboards during Phase 2 and adjust.
- **Grafana export wrapper:** Some export tools produce `{"dashboard": {...}, "meta": {...}}` rather than the bare dashboard object. This is flagged in PITFALLS.md; confirm during Phase 1 parser testing whether any of the sample dashboards use this format.

## Sources

### Primary (HIGH confidence)
- [Grafana Dashboard JSON model — official docs](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/)
- [Grafana GitHub Issue #20253 — row panel collapsed/expanded nesting](https://github.com/grafana/grafana/issues/20253)
- [Anthropic Structured Outputs — official docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- [anthropic PyPI](https://pypi.org/project/anthropic/) — version 0.84.0 confirmed current (Feb 2026)
- [click PyPI / docs](https://click.palletsprojects.com/en/stable/changes/) — version 8.3.1 current
- [rich PyPI / GitHub](https://github.com/Textualize/rich) — version 14.3.3 current
- [pydantic docs](https://docs.pydantic.dev/latest/) — v2.12.5 current

### Secondary (MEDIUM confidence)
- [Grafana AI tools product page](https://grafana.com/products/cloud/ai-tools-for-observability/) — competitor landscape
- [PromLens GitHub](https://github.com/prometheus/promlens) — competitor feature comparison
- [uv official docs](https://docs.astral.sh/uv/) — package manager recommendation
- [Grafana dashboard best practices](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/) — row/panel organization patterns
- [Towards Data Science: Anthropic structured outputs hands-on](https://towardsdatascience.com/hands-on-with-anthropics-new-structured-output-capabilities/)

### Tertiary (MEDIUM/LOW confidence)
- [Python packaging 2025 comparison — Medium](https://medium.com/@dynamicy/python-build-backends-in-2025-what-to-use-and-why-uv_build-vs-hatchling-vs-poetry-core-94dd6b92248f) — cross-checked with uv official docs
- [AI portfolio evaluation — projectpro.io](https://www.projectpro.io/article/artificial-intelligence-portfolio/1140) — portfolio reviewer expectations

---
*Research completed: 2026-03-06*
*Ready for roadmap: yes*
