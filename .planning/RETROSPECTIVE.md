# Retrospective

## Milestone: v1.0 — MVP

**Shipped:** 2026-03-06
**Phases:** 3 | **Plans:** 10

### What Was Built

- Grafana JSON parser handling 5 format variants (modern, legacy, collapsed rows, wrapper, missing fields) with 12 passing tests
- 8 frozen Pydantic v2 domain models with camelCase alias support for direct Grafana JSON ingestion
- AIClient with row-level batching, structured Pydantic response schemas, and tenacity retry
- Pure render_guide() producing structured markdown (header, variables table, rows, "How Panels Relate", Quick Reference)
- Click/Rich CLI with single-file and directory modes, stderr/stdout separation
- 3 sample Kubernetes dashboards, pre-generated output guide, README with product story and Product Learnings

### What Worked

- **TDD red-green-refactor**: Plan 01 created all test stubs first; Plans 02 and 03 made them green. No test wrote after the fact.
- **Pydantic v2 schemas for AI responses**: Passing Pydantic models to `messages.parse()` eliminated all post-processing heuristics. The renderer is a pure function with zero JSON parsing logic.
- **Row-level batching as a product decision**: Framing batching as a product choice (not just an optimization) produced better "How Panels Relate" content and shaped the architecture toward sibling-panel context.
- **Pre-generated output from the start**: Committing the demo output file created a concrete quality bar that every other decision referenced.

### What Was Inefficient

- Phase 2 plan numbering (3/4 in ROADMAP) was stale at milestone close — the ROADMAP progress table was never updated after Plan 02-04 completed. STATE.md also had stale progress percentages.
- Portfolio artifact content mismatches (GAP-1, GAP-2): the demo output file was generated from the wrong dashboard, and the README demo snippet was hand-crafted rather than using real output. Required a post-audit regeneration step.
- Sample dashboard filenames don't match their Grafana dashboard titles (k8s-views-global.json contains "Kubernetes / Views / Pods"). Created confusion during audit.

### Patterns Established

- `TYPE_CHECKING` guard for cross-module imports that would create circular dependencies at runtime
- `Console(stderr=True)` at module level for CLI tools that need stderr/stdout separation
- xfail stub pattern: mark module with `pytestmark = pytest.mark.xfail(strict=False)` so full suite stays green during wave-0 scaffold phase
- Two-pass row grouping in parser: accumulate panels into current_row_panels, flush on next row marker

### Key Lessons

- Verify portfolio artifact content (not just presence) during the phase that creates them — the verifier checked file existence and line counts but not whether output was generated from the claimed input.
- Keep ROADMAP.md progress table in sync when plans complete; stale "3/4 In Progress" for a complete phase is confusing at milestone review.
- Sample file naming should match dashboard title to avoid confusion: `k8s-views-pods.json` should contain "Views / Pods", not `k8s-views-global.json`.

### Cost Observations

- Model mix: balanced profile (sonnet for execution, verifier, integration check)
- Sessions: 1 day, ~38 commits
- Notable: row-level batching kept API calls to 7 for a 25-panel dashboard (target was 4-6 for 20 panels — within range)

---

## Cross-Milestone Trends

| Milestone | Phases | Plans | Requirements | Duration | Status |
|-----------|--------|-------|-------------|----------|--------|
| v1.0 MVP | 3 | 10 | 36/36 | 1 day | shipped |
