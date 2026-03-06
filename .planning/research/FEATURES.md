# Feature Research

**Domain:** CLI tool — Grafana dashboard JSON to human-readable documentation via AI
**Researched:** 2026-03-06
**Confidence:** HIGH (primary domain is well-understood; comparator landscape is thin, so differentiators are inferred from gap analysis)

---

## Feature Landscape

### Table Stakes (Users Expect These)

Features a portfolio reviewer or SRE user will assume exist. Missing any of these causes immediate dismissal.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Parse Grafana dashboard JSON | The whole premise — if it can't reliably read real dashboards, nothing else matters | MEDIUM | Must handle both legacy `rows[]` and modern `panels[]` formats; collapsed rows are a real-world gotcha |
| Per-panel "what it shows" description | Every AI explanation tool produces at least a summary per unit; this is the floor | LOW | Generic summaries ("this panel shows CPU") are a failure; must be operationally specific |
| Per-panel "when to worry" guidance | SRE audience expects runbook-style guidance, not just descriptions | MEDIUM | Requires AI to reason about thresholds + query semantics together; the hardest table-stakes item |
| Threshold extraction and explanation | Grafana dashboards encode warning/critical thresholds; ignoring them is a visible omission | MEDIUM | Some panels have no thresholds — must handle gracefully without surfacing errors |
| Variables/template variables documented | Variables are central to Grafana dashboards; an SRE will immediately notice if they are undocumented | LOW | Table format: name, type, current value, description |
| CLI entry point (`--help`, file arg, stdout) | Any CLI tool is expected to have standard argument handling and help text | LOW | `click` handles this; bare minimum is `describe <file>` and `--output <file>` |
| Markdown output | The default output format for documentation in SRE/DevOps tooling; plain text is insufficient | LOW | Structured markdown with headers, tables, code blocks for queries |
| Graceful handling of missing fields | Real dashboards are messy; a tool that crashes on an empty `targets[]` array is not production-quality | LOW | Emit a note ("no query configured") rather than crashing or silently omitting |
| Pre-generated sample output in repo | Reviewers will not set up an API key to evaluate portfolio quality — they need output they can read immediately | LOW | Static file; the single highest-leverage credibility move for a portfolio piece |
| README with product framing | A raw code dump signals a developer project; a PM portfolio piece needs narrative | LOW | Story: problem → solution → design decisions → product learnings |

### Differentiators (Competitive Advantage)

Features that are not present in Grafana Assistant, PromLens, or generic AI doc tools, and that demonstrate PM-level thinking.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| "How Panels Relate" section | Grafana Assistant explains individual panels; no tool explains the *story* a dashboard tells as a whole | HIGH | Requires row-level batching so AI sees sibling panels together; the batching decision enables this directly |
| Incident quick-reference cheatsheet | An SRE during an incident doesn't read documentation — they scan a quick-ref card | MEDIUM | Separate AI call: "top 5 things to check first, in priority order" from across the whole dashboard |
| Row/section structure preserved in output | Grafana dashboards are organized by rows for a reason; flat panel lists miss the operational grouping | LOW | Group output by row header, not panel index; maps to how SREs actually use the dashboard |
| Explicit design decision documentation in README | Shows PM thinking: why batch by row, not per panel? why JSON output format from Claude? why no Grafana API? | LOW | The "Product Learnings" section is a portfolio differentiator, not a code feature |
| Real production dashboards as sample input | Using community Kubernetes dashboards (dotdc/grafana-dashboards-kubernetes) signals awareness of the real user base | LOW | Not a code feature — a curation decision with high credibility signal |
| Rich terminal progress output | Professional CLI tools use rich progress reporting; `print()` statements signal prototype quality | LOW | `rich` library: live progress bar, row-by-row status, final summary table |
| Structured AI response format (JSON schema) | Generic text generation from Claude produces unreliable output; structured JSON allows reliable slot-filling | MEDIUM | Prompt engineering discipline: enforce JSON schema in system prompt, validate in parser |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Web UI / browser dashboard | Makes it "more accessible"; looks more polished | Blows scope to weeks; shifts the project from "CLI tool showing AI integration" to "full-stack app"; dilutes the PM framing | Stay CLI; the README and sample output ARE the portfolio surface |
| Grafana HTTP API integration | "Real" tools connect to live instances | Requires running Grafana, auth tokens, network access — eliminates portability for portfolio reviewers | JSON export is the correct transport; every Grafana user can export JSON in 3 clicks |
| Per-panel API calls | Simpler to implement; one-call-per-panel seems obvious | 20-panel dashboard = 20 API calls; expensive, slow, and loses cross-panel context that enables "How Panels Relate" | Batch by row (3-8 panels per call) — fewer calls, richer context |
| PDF output | Looks more "official" | Requires heavyweight dependencies (wkhtmltopdf, weasyprint); markdown renders natively in GitHub, Notion, Confluence | Markdown only; renders everywhere the audience already works |
| Database / state storage | Enables history, diffing dashboards over time | Stateless batch tool is the right model for a portfolio piece; adding storage adds ops complexity with no portfolio benefit | Stateless; run it again if needed |
| Support for all panel types | Completeness is tempting | Exotic plugin panels (geomap, canvas, flowchart) are long-tail; building full support delays shipping | Graceful fallback: emit "Panel type `geomap` — documentation not supported" rather than crashing |
| Interactive / chat-style interface | AI tools trend toward chat UX | Interactive mode requires session state, streaming, and input handling — scope explosion for marginal portfolio value | Single-shot batch generation; run → read → done |
| Config file / profiles | Power-user feature for real tools | No recurring use case in a portfolio demo; adds documentation surface without demonstrating anything new | CLI flags only; keep the interface surface minimal |

---

## Feature Dependencies

```
[JSON Parser — rows + panels]
    └──required by──> [Per-panel description generation]
                          └──required by──> [Row-structured markdown output]
                                                └──required by──> [Incident quick-reference cheatsheet]

[JSON Parser — rows + panels]
    └──required by──> [Variables table]

[Row-level batching in API calls]
    └──enables──> [How Panels Relate section]
    └──required by──> [API efficiency target (4-6 calls / 20-panel dashboard)]

[Structured JSON output from Claude]
    └──required by──> [Reliable slot-filling of descriptions back to correct panels]
    └──required by──> [How Panels Relate section] (needs consistent schema to merge row results)

[Pre-generated sample output]
    └──depends on──> [All generation features complete] (generated once and committed)

[Rich terminal progress]
    └──enhances──> [Row-level batching] (progress maps naturally to rows-as-units-of-work)

[Threshold extraction]
    └──enhances──> [Per-panel "when to worry"] (thresholds are the primary signal for worry conditions)
```

### Dependency Notes

- **JSON Parser must come first:** Every other feature consumes its output. The two-format problem (legacy `rows[]` vs modern `panels[]`) must be solved here, not deferred.
- **Row-level batching enables "How Panels Relate":** This is the key architectural decision — batching is not just an efficiency optimization, it is what makes the relational insight feature possible.
- **Structured JSON from Claude is load-bearing:** Without it, descriptions cannot be reliably mapped back to the correct panels when a batch returns. This is a prompt engineering discipline, not a stretch goal.
- **Pre-generated sample depends on everything else:** It should be generated last, once output quality is acceptable, and committed to the repo as a static artifact.

---

## MVP Definition

### Launch With (v1)

- [ ] JSON parser handling both `rows[]` and `panels[]` formats, including nested/collapsed rows — without this nothing works
- [ ] Panel extraction: type, title, description, targets (PromQL/LogQL), thresholds — the data surface for AI prompts
- [ ] Row-level batching to Claude with structured JSON schema response — the core AI integration
- [ ] Per-panel "what it shows" + "when to worry" + "thresholds explained" descriptions — the primary user value
- [ ] "How Panels Relate" per row — the key differentiator over Grafana Assistant
- [ ] Markdown rendering: dashboard header, variables table, panels organized by row, incident quick-reference — the output artifact
- [ ] CLI with `click`: single file input, `--output` flag for file vs stdout — minimum usable interface
- [ ] Rich progress output with row-level status — signals production quality
- [ ] Graceful fallback for missing fields and unsupported panel types — required for real dashboards
- [ ] Pre-generated sample output committed to repo — critical for portfolio credibility without API key
- [ ] README with product story and "Product Learnings" section — the PM portfolio artifact

### Add After Validation (v1.x)

- [ ] Directory mode (process all `.json` files in a folder) — add if reviewers ask "can it handle a whole team's dashboard folder"
- [ ] `--format` flag for different output structures — add only if a second output format (e.g., Confluence wiki markup) has a clear use case

### Future Consideration (v2+)

- [ ] Dashboard diff documentation ("what changed between v1 and v2 of this dashboard") — interesting but requires state
- [ ] Grafana API integration as an optional transport (`--from-grafana-url`) — useful for real deployments, out of scope for portfolio
- [ ] LogQL/TraceQL query explanation parity with PromQL — worth building if the tool gets real users

---

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| JSON parser (both formats + nested rows) | HIGH | MEDIUM | P1 |
| Per-panel AI descriptions (what/when/thresholds) | HIGH | MEDIUM | P1 |
| Row-level batching to Claude | HIGH | MEDIUM | P1 |
| Structured JSON output from Claude | HIGH | MEDIUM | P1 |
| How Panels Relate (row-level relational insight) | HIGH | LOW (enabled by batching) | P1 |
| Markdown output with row structure | HIGH | LOW | P1 |
| Pre-generated sample output in repo | HIGH | LOW | P1 |
| README with product framing + learnings | HIGH | LOW | P1 |
| Incident quick-reference cheatsheet | MEDIUM | LOW | P2 |
| Variables table | MEDIUM | LOW | P2 |
| Rich terminal progress (rich library) | MEDIUM | LOW | P2 |
| CLI directory mode | LOW | LOW | P3 |
| Additional output formats | LOW | MEDIUM | P3 |

**Priority key:**
- P1: Must have for launch — missing any P1 item makes the portfolio piece incomplete
- P2: Should have — adds polish and operational credibility
- P3: Nice to have — defer until P1 and P2 are solid

---

## Competitor Feature Analysis

| Feature | Grafana Assistant | PromLens | Generic AI doc tools | This Tool |
|---------|-------------------|----------|----------------------|-----------|
| Works from exported JSON (no live instance) | No — requires Grafana Cloud | No — requires Prometheus | N/A | Yes — key differentiator |
| Per-panel explanation | Yes (interactive, one at a time) | No | Generic | Yes (batch, structured) |
| "When to worry" / threshold guidance | Partial (context-aware but not systematic) | No | No | Yes — primary value prop |
| Cross-panel relational insight | No | No | No | Yes — unique |
| Incident quick-reference | No | No | No | Yes |
| Output artifact (markdown file) | No — ephemeral chat | No | Yes (generic) | Yes — structured, opinionated |
| CLI interface | No | No | Varies | Yes |
| Works without live Grafana instance | No | No | N/A | Yes |

**Gap conclusion:** No existing tool produces structured, portable, SRE-oriented documentation from a Grafana dashboard JSON export. Grafana Assistant covers interactive explanation but requires a live cloud instance and does not produce a persistent document. This tool occupies an uncontested niche.

---

## Sources

- [Grafana Assistant onboarding blog post (Aug 2025)](https://grafana.com/blog/2025/08/14/ai-for-grafana-onboarding-get-your-teams-started-quicker-with-grafana-assistant/)
- [Grafana AI and observability product page](https://grafana.com/products/cloud/ai-tools-for-observability/)
- [PromLens — PromQL query builder, analyzer, explainer](https://github.com/prometheus/promlens)
- [Grafana dashboard best practices (official docs)](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/)
- [AI CLI tools landscape 2025 — LogRocket](https://blog.logrocket.com/tested-5-ai-cli-tools/)

---
*Feature research for: Grafana dashboard documentation generator CLI*
*Researched: 2026-03-06*
