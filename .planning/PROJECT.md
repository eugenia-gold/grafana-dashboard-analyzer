# Grafana Dashboard Description Generator

## What This Is

A portfolio project for a PM (AI) role at Grafana Labs that demonstrates a key product gap: Grafana dashboards are powerful but opaque to newcomers. This CLI tool reads any Grafana dashboard JSON and generates a human-readable "Dashboard Guide" — a structured markdown document explaining every panel, its queries, thresholds, and operational significance. It's the reverse of Grafana Assistant's dashboard creation: instead of natural language → dashboard, it's dashboard → natural language documentation.

This is a well-scoped demo using real Kubernetes community dashboards, clean Python code, a strong README with product framing, and pre-generated sample output so reviewers can evaluate the quality without running anything.

## Core Value

A new SRE can read the generated guide on day 1 and understand what every panel monitors and when to worry — no PromQL knowledge required.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Parse Grafana dashboard JSON (both legacy rows[] and modern panels[] formats)
- [ ] Extract panels, queries (PromQL/LogQL), thresholds, variables, metadata
- [ ] Handle nested panels in collapsed rows
- [ ] Batch panels by row/section for Claude API calls (3-8 panels per call)
- [ ] Generate "what it shows", "when to worry", and "thresholds explained" per panel
- [ ] Render structured markdown guide: header, variables table, panels by row, relationships, incident quick reference
- [ ] CLI entry point with click: single file, directory, and stdout/file output modes
- [ ] Rich terminal progress output with panel counts, row processing, and summary
- [ ] Include 3 sample Kubernetes dashboards in repo
- [ ] Include pre-generated sample output (k8s-views-global-guide.md) — viewable without API key
- [ ] README with product story, demo output, how it works, product learnings
- [ ] Handle missing fields gracefully (no thresholds, empty targets, empty descriptions)
- [ ] Graceful fallback for unsupported panel types

### Out of Scope

- Web UI — CLI only, per spec
- Grafana instance/API integration — works from exported JSON files only
- Database or caching — stateless batch tool
- PDF generation — markdown only
- Interactive features — batch document generator
- Exotic plugin panel support — graceful fallback message for unsupported types

## Context

This is a portfolio piece targeting a PM (AI) role at Grafana Labs. The framing matters as much as the code: the README should tell a compelling product story about dashboard documentation as an underserved gap. The "Product Learnings" section in the README is a key differentiator — it shows PM-level thinking about AI accuracy tradeoffs, batching as a product design decision, and the operational value of "when to worry" over generic descriptions.

Sample dashboards come from the dotdc/grafana-dashboards-kubernetes community repo — real production dashboards used by thousands of Grafana users, representing the primary Grafana audience (Kubernetes operators / SREs).

## Constraints

- **Tech stack**: Python 3.11+, Anthropic Claude API (claude-sonnet-4-20250514), click, rich — no deviations
- **No Grafana instance needed**: Tool works entirely from exported JSON files
- **API efficiency**: Aim for 4-6 total API calls for a 20-panel dashboard (batch by row, plus overview and incident cheatsheet calls)
- **Output quality bar**: Descriptions must be genuinely useful to a new hire — generic panel summaries are a failure

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Batch panels by row (not one per call) | Reduces API calls and gives AI context about related panels — enables "How Panels Relate" section | — Pending |
| JSON output format from Claude | Structured responses allow reliable parsing and slotting descriptions back to correct panels | — Pending |
| Pre-generated sample output in repo | Reviewers can evaluate quality without API key — critical for portfolio credibility | — Pending |
| CLI-only, no web UI | Keeps scope tight, matches stated constraints, right tool for the job | — Pending |

---
*Last updated: 2026-03-06 after initialization*
