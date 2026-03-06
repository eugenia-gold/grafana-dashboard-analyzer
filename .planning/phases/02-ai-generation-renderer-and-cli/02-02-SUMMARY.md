---
phase: 02-ai-generation-renderer-and-cli
plan: "02"
subsystem: api
tags: [anthropic, claude, pydantic, tenacity, structured-outputs, retry]

requires:
  - phase: 01-parser-and-domain-models
    provides: DashboardModel, RowModel, PanelModel, VariableModel domain models

provides:
  - AIClient class with tenacity retry for RateLimitError
  - PanelDescription, RowDescriptions, DashboardOverview, QuickReference Pydantic schemas
  - _chunk_row() batching function splitting rows into max-8-panel sublists
  - Three prompt builder functions for row, overview, and quick-reference generation

affects:
  - 02-03-renderer (consumes RowDescriptions, DashboardOverview, QuickReference)
  - 02-04-cli (invokes AIClient.describe_row, describe_overview, describe_quick_reference)

tech-stack:
  added: [tenacity>=8.0]
  patterns:
    - GA/beta Anthropic SDK path fallback (try messages.parse, catch AttributeError, retry with beta.messages.parse)
    - Tenacity retry decorator wrapping _parse() for transparent RateLimitError recovery
    - Pydantic BaseModel response schemas passed directly as output_format to messages.parse

key-files:
  created:
    - dashboard_describer/ai_client.py
    - tests/test_ai_client.py
  modified: []

key-decisions:
  - "GA path (messages.parse) tried first; AttributeError falls back to beta SDK path — keeps code forward-compatible without gating on version check"
  - "Retry on RateLimitError only (not all exceptions); reraise=True after 6 attempts so callers see the error"
  - "_chunk_row returns [] for empty panels, not [[]] — avoids spurious empty API calls downstream"
  - "Prompt builders are private module-level functions (not methods) — simplifies unit testing without AIClient instantiation"

patterns-established:
  - "Response schema as output_format: Pydantic model class passed directly to messages.parse(output_format=...) for structured output"
  - "call_count property: incrementing _call_count inside _parse() enables callers to verify how many actual API calls occurred"

requirements-completed: [AI-01, AI-02, AI-03, AI-04, AI-05, AI-06, AI-07, AI-08, AI-09, AI-10]

duration: 8min
completed: 2026-03-06
---

# Phase 02 Plan 02: AI Client Summary

**Anthropic Claude AI client with tenacity retry, four Pydantic structured-output schemas, _chunk_row() batching, and three prompt builders for row/overview/quick-reference generation**

## Performance

- **Duration:** 8 min
- **Started:** 2026-03-06T17:57:35Z
- **Completed:** 2026-03-06T18:05:00Z
- **Tasks:** 2 (Task 1: schemas/chunking/prompts/AIClient, Task 2: retry test)
- **Files modified:** 2

## Accomplishments

- Created `ai_client.py` with all four Pydantic response schemas (PanelDescription, RowDescriptions, DashboardOverview, QuickReference)
- Implemented `_chunk_row()` with empty-guard and list-comprehension batching
- Built three prompt builders with specific metric/threshold instruction language
- AIClient with `@retry` tenacity decorator and GA/beta SDK path fallback
- All 4 tests pass (test_chunk_row_splits_large_row, test_chunk_row_empty, test_row_descriptions_schema, test_retry_on_rate_limit)
- Full 21-test suite remains green

## Task Commits

1. **Task 1 (RED): add failing tests** - `cb40cb6` (test)
2. **Task 1/2 (GREEN): implement ai_client.py** - `c546bc6` (feat)

## Files Created/Modified

- `dashboard_describer/ai_client.py` - AIClient class, 4 Pydantic schemas, _chunk_row(), 3 prompt builders
- `tests/test_ai_client.py` - 4 tests covering chunking, schema validation, and retry behavior

## Decisions Made

- GA path tried first with AttributeError fallback to beta — avoids SDK version gating
- Retry decorator uses `reraise=True` after 6 attempts — callers see RateLimitError if all retries exhausted
- `_chunk_row` returns `[]` (not `[[]]`) for empty panels list
- tenacity installed via `pip3 install --break-system-packages` since not pre-installed despite being in requirements.txt

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Installed missing tenacity package**
- **Found during:** Task 1 (GREEN phase — running tests after implementation)
- **Issue:** `tenacity` was in requirements.txt but not installed in the Python environment
- **Fix:** `pip3 install tenacity --break-system-packages`
- **Files modified:** None (environment fix only)
- **Verification:** `import tenacity` succeeds; all 4 tests pass
- **Committed in:** n/a (environment-only fix)

---

**Total deviations:** 1 auto-fixed (1 blocking — missing package install)
**Impact on plan:** Necessary environment fix; no scope creep.

## Issues Encountered

None beyond the tenacity package install above.

## Next Phase Readiness

- `ai_client.py` fully implemented and tested — renderer (02-03) and CLI (02-04) can import AIClient and all response schemas
- `describe_row()`, `describe_overview()`, `describe_quick_reference()` are ready to be called with Phase 1 domain models
- `call_count` property available for progress tracking in CLI

---
*Phase: 02-ai-generation-renderer-and-cli*
*Completed: 2026-03-06*
