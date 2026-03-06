# Pitfalls Research

**Domain:** Python CLI tool — Grafana dashboard JSON parser with Claude AI description generation
**Researched:** 2026-03-06
**Confidence:** HIGH (Grafana JSON structure), MEDIUM (Claude API patterns), MEDIUM (portfolio framing)

---

## Critical Pitfalls

### Pitfall 1: Collapsed Row Panel Nesting Inconsistency

**What goes wrong:**
Panels within a Grafana row appear in two completely different locations in the JSON depending on whether the row is collapsed or expanded. When a row is **expanded**, its panels are at the top-level `panels` array and the row's own `panels: []` is empty. When the same row is **collapsed**, the panels move into the row panel's nested `panels` array and vanish from the top level. A parser that only iterates `dashboard.panels` will silently skip every panel inside a collapsed row.

**Why it happens:**
Grafana's serialization reflects UI state, not a stable schema. Dashboard exports from colleagues or community repos (like dotdc/grafana-dashboards-kubernetes) may have been saved with certain rows collapsed — you don't control this. Developers assume a flat structure from the first dashboard they test, then miss the nesting edge case.

**How to avoid:**
Walk the `panels` array with a recursive helper. For every item where `type == "row"`, check if `item.panels` is non-empty — if so, recursively collect from there. Never assume panels are only at the root level. Test with at least one dashboard that has a collapsed row (save it collapsed before exporting).

**Warning signs:**
- Panel count from your parser is suspiciously lower than what you see in the Grafana UI
- Rows appear in output with zero panels underneath them
- A dashboard with 30 visible panels parses as having only 15

**Phase to address:** JSON parsing phase (Phase 1 / core extraction)

---

### Pitfall 2: Claude Returns Mismatched Panel IDs in Batch JSON Response

**What goes wrong:**
When you send a batch of panels to Claude and ask for a JSON response keyed by panel ID, Claude may return keys that don't match the IDs you sent — slight variations (string vs. integer, wrong ID for similar-sounding panels), or it silently drops panels from the response entirely. Slotting responses back to the wrong panel produces subtly wrong documentation with no error raised.

**Why it happens:**
LLMs are generative, not deterministic. Without strict schema enforcement, Claude may re-index panels from 1, use title-derived keys, or skip a panel it found ambiguous. The prompt says "return JSON keyed by panel ID" but without a JSON schema contract, the model has freedom to interpret this.

**How to avoid:**
Use the Anthropic structured outputs feature (available since November 2025 with `anthropic-beta: structured-outputs-2025-11-13` on claude-sonnet-4-5 and newer). Define a Pydantic schema for the response shape — a list of objects each containing `panel_id` (integer, required) plus description fields. After receiving the response, always validate that every `panel_id` in the response was in the request set, and that no input panels are missing. Log a warning and emit a fallback description for any panel not covered.

**Warning signs:**
- Response JSON has fewer keys than panels you sent
- Panel descriptions appear for the wrong panel title
- Any panel description that doesn't mention the panel's metric name

**Phase to address:** Claude API integration phase (Phase 2)

---

### Pitfall 3: Generic "This panel shows metrics" Descriptions That Fail the Quality Bar

**What goes wrong:**
Claude generates technically correct but useless descriptions: "This panel displays CPU usage over time" instead of "CPU throttling rate for containers — spikes above 5% indicate the container is hitting its CPU limit; correlate with OOMKill panels in the row above." The tool ships but produces zero value for the target SRE audience.

**Why it happens:**
The default prompt asks Claude to "describe" the panel. Without domain framing, operational context requirements, and explicit instruction to reason from the PromQL expression, Claude defaults to surface-level summaries. The model doesn't know the output is for a new hire on day 1 trying to understand when to page someone.

**How to avoid:**
The system prompt must include three mandatory elements: (1) audience definition ("you are writing for an SRE with no PromQL knowledge"), (2) output contract ("each description must include: what the metric measures, what a normal vs. alarming value looks like, and what action to take when it spikes"), (3) PromQL reasoning instruction ("read the expr field and explain what the query measures in plain English, not just the panel title"). Evaluate output against real dashboards before shipping. If a description doesn't mention a threshold or an action, it fails.

**Warning signs:**
- Descriptions average under 2 sentences
- No descriptions contain the words "worry," "spike," "alert," or "threshold"
- The panel title is repeated verbatim as the first sentence of every description

**Phase to address:** Prompt engineering (Phase 2), validated during sample output generation (Phase 3)

---

### Pitfall 4: Missing Fields Cause KeyError Crashes on Real Dashboards

**What goes wrong:**
Community dashboards routinely omit optional fields: no `thresholds` object, no `description` field, empty `targets` array, `datasource` as a plain string instead of `{"type": "...", "uid": "..."}` object (older format), `expr` field missing on non-Prometheus targets. A parser written against a clean example dashboard will crash or produce garbage on the first real-world dashboard.

**Why it happens:**
Grafana's schema has evolved significantly. `schemaVersion` ranges from the 20s (legacy) to 42+ (current Kubernetes-style format). Community dashboards reflect years of export-and-reimport cycles. The datasource field alone changed from a plain string to an object in Grafana v8. The `targets[].expr` field is Prometheus-specific — LogQL panels use `query`, other datasources use different field names.

**How to avoid:**
Use `.get()` everywhere with typed defaults. Never use `panel["thresholds"]` — use `panel.get("thresholds", {})`. Write a `safe_extract_queries(panel)` function that checks datasource type before accessing query fields. Write a schema normalizer that runs first and emits a standardized internal representation regardless of input format. Test against all three sample dashboards plus one older export.

**Warning signs:**
- Parser works perfectly on your one test dashboard, but fails on any other
- `KeyError: 'expr'` or `KeyError: 'thresholds'` in production runs
- `str` vs `dict` type errors when accessing datasource properties

**Phase to address:** JSON parsing phase (Phase 1)

---

### Pitfall 5: API Call Count Blows Up on Large Dashboards

**What goes wrong:**
A 40-panel dashboard with 8 rows makes 8 batch calls (one per row), plus an overview call and an incident cheatsheet call — 10 calls total. That's acceptable. But a dashboard with 15 shallow rows of 2-3 panels each, or a dashboard with no rows at all (flat panel list), causes either too many small calls or one massive context-window-filling call. Both break the 4-6 call budget and degrade output quality.

**Why it happens:**
The batching strategy "one call per row" assumes rows have 3-8 panels. Real dashboards violate this assumption frequently. The dotdc Kubernetes dashboards have well-structured rows, but arbitrary community dashboards don't.

**How to avoid:**
Implement adaptive batching: if a row has fewer than 3 panels, merge it with the adjacent row. If a row has more than 10 panels, split it. For dashboards with no rows at all, create synthetic groups by `gridPos.y` proximity (panels within the same horizontal band). Cap any single batch at 8 panels. Add a preflight count log so users see "Processing 6 batches" before the API calls start.

**Warning signs:**
- API call count exceeds 10 on any single dashboard
- A single batch contains more than 10 panels
- Dashboard with no `type: "row"` panels produces a single call with all panels

**Phase to address:** Batching logic (Phase 2)

---

### Pitfall 6: Portfolio Piece Looks Like a Toy Because Sample Output Is Low Quality

**What goes wrong:**
The pre-generated sample output (k8s-views-global-guide.md) is the first thing a Grafana Labs hiring manager will read. If it contains generic descriptions, wrong threshold values, or obviously hallucinated metric explanations, the project damages rather than supports the application. Reviewers evaluate the *output quality* before they evaluate the code.

**Why it happens:**
Developers iterate on code and generate sample output once at the end without quality-reviewing it the way a user would. A technically correct JSON parser + API integration can still produce mediocre descriptions if the prompt wasn't calibrated against real Kubernetes metrics.

**How to avoid:**
Treat sample output generation as a release gate, not a final step. After generating, read the entire guide as if you are an SRE seeing it for the first time. Specifically verify: (1) every panel description mentions the specific metric name from the PromQL, (2) every threshold section has actual values (not "a high value"), (3) the "when to worry" guidance maps to realistic operational scenarios. Regenerate if any description is less than 3 sentences. Budget time for 2-3 regeneration cycles with prompt refinements.

**Warning signs:**
- Threshold descriptions say "high values indicate a problem" without a number
- The incident quick reference section is generic rather than tied to the specific dashboard's panels
- Any description could apply to a different panel without modification

**Phase to address:** Sample output generation and README creation (Phase 3)

---

### Pitfall 7: CLI Error Messages Are Opaque When Things Go Wrong

**What goes wrong:**
When the API key is missing, rate-limited, or a dashboard file is malformed, the tool prints a Python traceback instead of a human message. The tool feels unfinished. For a portfolio project where the reviewer may try running it, this is a visible quality signal.

**Why it happens:**
Error handling is treated as an afterthought. `click` provides `click.echo` and `click.ClickException` but they must be used deliberately. `anthropic.APIStatusError` and `json.JSONDecodeError` are both catch-able with specific messages but require explicit try/except structure.

**How to avoid:**
Wrap the entire main processing pipeline in a top-level try/except that catches `anthropic.AuthenticationError` ("No API key found — set ANTHROPIC_API_KEY"), `anthropic.RateLimitError` ("Rate limited — wait 60 seconds and retry"), `json.JSONDecodeError` with the filename ("Invalid JSON in {path} — is this a Grafana dashboard export?"), and `FileNotFoundError`. Use `rich.console.Console` to print errors in red. Never let a stack trace reach the user.

**Warning signs:**
- Running the tool with a bad API key shows a Python traceback
- Running on a non-dashboard JSON file shows `KeyError`
- No test for the "file not found" case

**Phase to address:** CLI implementation (Phase 2)

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Parse only `panels` top-level, skip row nesting | Simpler first pass | Silently drops all collapsed row panels on real dashboards | Never — collapsed rows are common |
| Ask Claude to return JSON without a schema | Faster to implement | Mismatched panel IDs, missing entries, silent wrong outputs | Never for output mapped back to panel IDs |
| Hard-code `panel["targets"][0]["expr"]` | Works on clean dashboards | KeyError on mixed-datasource, empty targets, or LogQL panels | Never |
| Write prompts once, never review output quality | Ship faster | Low-quality output that undermines the portfolio goal | Never — output IS the product |
| Skip Rich progress bars, use print() | Saves time | CLI feels amateur; no feedback during 30-60s API processing | Never for a portfolio piece |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Anthropic API | Using `response.content` as a string directly | Use `response.content[0].text` — content is a list of blocks |
| Anthropic structured outputs | Using prompt-only JSON instructions | Use the beta structured outputs header with a Pydantic schema for guaranteed parsing |
| Anthropic API | Not setting `max_tokens` | Always set `max_tokens` — omitting it causes unpredictable truncation on long batches |
| Grafana JSON export | Assuming file is the dashboard directly | Some export tools wrap the dashboard in `{"dashboard": {...}, "meta": {...}}` — check for this wrapper |
| Grafana datasource field | `panel["datasource"]` as a string | Since Grafana v8, datasource is `{"type": "prometheus", "uid": "abc"}` — handle both formats |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| One API call per panel | 30+ API calls for a 30-panel dashboard; slow, expensive | Batch 3-8 panels per call grouped by row | Any dashboard over 5 panels |
| Sending full raw panel JSON to Claude | Token usage explodes; context window may fill | Pre-extract only relevant fields (title, description, targets, thresholds) before sending | Dashboards with large `fieldConfig.overrides` arrays |
| No adaptive batching for rowless dashboards | Single call with all panels hits context limits | Group by `gridPos.y` proximity when no rows exist | Flat dashboards over 15 panels |

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| API key in code or hardcoded in script | Key committed to public repo, portfolio becomes a liability | Always read from `ANTHROPIC_API_KEY` env var via `os.environ.get()` or `python-dotenv`; add `.env` to `.gitignore` |
| Printing full API error responses to stdout | May expose API key fragments or internal endpoints in logs | Catch `anthropic.APIError` and log only the message field, not the full response object |

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| No progress feedback during API calls | 30-60 second silence makes the tool appear frozen | Use `rich.Progress` with a spinner showing "Processing row: {row_title} (panels {n}/{total})" |
| Output markdown lacks section anchors | Long guide is hard to navigate in GitHub preview | Add a Table of Contents with `[Panel Name](#panel-name)` links at the top of each generated guide |
| Crashing when a panel type is unsupported | One `news` or `logs` panel stops the entire run | Check panel type before processing; emit a graceful placeholder: "Panel type 'news' — description not applicable" |
| No summary line at CLI exit | User doesn't know how many panels were processed or where output went | Print "Generated guide: {output_path} ({n} panels, {n_rows} rows, {n_calls} API calls)" on success |

---

## "Looks Done But Isn't" Checklist

- [ ] **Row handling:** Tested with a dashboard that has at least one *collapsed* row — verify panel count matches the Grafana UI
- [ ] **Empty fields:** Tested with a panel that has no `thresholds`, no `description`, and no `targets` — no crash, graceful fallback text in output
- [ ] **Sample output quality:** Every description in k8s-views-global-guide.md mentions a specific metric value or threshold number
- [ ] **API key missing:** Running without `ANTHROPIC_API_KEY` set shows a clear user-facing error, not a traceback
- [ ] **Non-Grafana JSON:** Running on a random JSON file shows a clear error, not a `KeyError`
- [ ] **README demo section:** A hiring manager can read the README without running anything and understand what the tool produces and why it matters
- [ ] **Product Learnings section:** README explains at least one AI accuracy tradeoff and one batching design decision with product reasoning
- [ ] **Stdout mode:** `--output -` pipes clean markdown to stdout without progress bars mixed in

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Collapsed row parsing discovered late | MEDIUM | Add recursive walker; re-test all three sample dashboards; regenerate sample output if panel coverage changed |
| Sample output quality is mediocre | MEDIUM | Refine system prompt; regenerate; re-read output as an SRE would; repeat until descriptions reference specific metrics |
| Panel ID mismatch in batch response | HIGH (if in production) | Switch to structured outputs API; add validation layer that logs mismatches; add fallback for unmatched panels |
| Generic CLI error handling | LOW | Wrap main function in specific exception handlers; test each error path manually |

---

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Collapsed row nesting | Phase 1: JSON parsing | Run parser on a dashboard saved with at least one collapsed row; verify panel count matches UI |
| Missing fields / KeyError crashes | Phase 1: JSON parsing | Run parser on a panel with empty `targets`, no `thresholds`, string datasource — no exceptions raised |
| Panel ID mismatch from Claude | Phase 2: Claude API integration | Add assertion: set(response_ids) == set(request_ids) in tests |
| Generic descriptions | Phase 2: Prompt engineering | Manual review of 5 sample descriptions — each must mention a specific metric or threshold |
| API call count blowup | Phase 2: Batching logic | Log call count for each test dashboard; must be ≤10 for any 30-panel dashboard |
| Poor CLI error messages | Phase 2: CLI implementation | Run tool without API key; run on bad file; verify human-readable messages |
| Low quality sample output | Phase 3: Sample output and README | Read full generated guide as a new SRE; reject if any description is generic |
| Portfolio framing weak | Phase 3: README | Ask: does the README explain the *product gap*, not just the technical implementation? |

---

## Sources

- [Grafana Dashboard JSON model — official docs](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/)
- [Grafana GitHub Issue #20253: Row panel collapsed/expanded nesting inconsistency](https://github.com/grafana/grafana/issues/20253) — HIGH confidence, confirmed structural behavior
- [Anthropic Structured Outputs — official docs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) — HIGH confidence, feature confirmed in public beta Nov 2025
- [Anthropic: Reduce hallucinations](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations) — official guidance
- [Grafana Dashboard JSON schema v2](https://grafana.com/docs/grafana/latest/as-code/observability-as-code/schema-v2/) — schema evolution context
- [oneuptime.com: How to Create Grafana Dashboard JSON Model (2026)](https://oneuptime.com/blog/post/2026-01-30-grafana-dashboard-json-model/view) — schemaVersion ranges and Kubernetes-style format
- [AI portfolio hiring evaluation — projectpro.io](https://www.projectpro.io/article/artificial-intelligence-portfolio/1140) — MEDIUM confidence, community-sourced hiring manager expectations

---
*Pitfalls research for: Grafana Dashboard Description Generator (Python CLI + Claude AI)*
*Researched: 2026-03-06*
