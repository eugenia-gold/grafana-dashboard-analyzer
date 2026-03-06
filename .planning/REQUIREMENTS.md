# Requirements: Grafana Dashboard Description Generator

**Defined:** 2026-03-06
**Core Value:** A new SRE can read the generated guide on day 1 and understand what every panel monitors and when to worry — no PromQL knowledge required.

## v1 Requirements

### Parser

- [x] **PARSE-01**: Tool parses Grafana dashboard JSON in modern format (`panels[]` at root level, Grafana v5+)
- [x] **PARSE-02**: Tool parses Grafana dashboard JSON in legacy format (`rows[].panels[]` nested structure)
- [x] **PARSE-03**: Tool recurses into `row.panels[]` for collapsed rows (does not silently drop panels)
- [x] **PARSE-04**: Tool extracts dashboard metadata: title, description, tags, time range, refresh interval
- [x] **PARSE-05**: Tool extracts template variables: name, type, query, datasource
- [x] **PARSE-06**: Tool extracts panel fields: title, type, description, gridPos, datasource
- [x] **PARSE-07**: Tool extracts panel queries: PromQL/LogQL expressions (expr), legendFormat, refId
- [x] **PARSE-08**: Tool extracts panel field config: thresholds (color + value), unit, min/max
- [x] **PARSE-09**: Tool normalizes datasource field regardless of format (string vs `{type, uid}` object)
- [x] **PARSE-10**: Tool handles missing/optional fields gracefully without crashing (no thresholds, empty targets, empty descriptions)
- [x] **PARSE-11**: Tool identifies and skips `type: "row"` panels (section headers) and `type: "text"` panels (info panels), treating them as structural elements
- [x] **PARSE-12**: Tool outputs graceful fallback message for unsupported/exotic plugin panel types

### AI Generation

- [x] **AI-01**: Tool batches panels by row/section for Claude API calls (3-8 panels per batch, not one call per panel)
- [x] **AI-02**: Tool generates per-panel "what it shows" description explaining the PromQL query in plain language
- [x] **AI-03**: Tool generates per-panel "when to worry" guidance based on metric, thresholds, and SRE domain knowledge
- [x] **AI-04**: Tool generates per-panel "thresholds explained" when thresholds are present (what each color/level means)
- [x] **AI-05**: Tool generates dashboard overview: purpose, data source, refresh rate, default time range
- [x] **AI-06**: Tool generates "How Panels Relate" section describing cross-panel connections and patterns
- [x] **AI-07**: Tool generates "Quick Reference: What to Check During an Incident" cheat sheet
- [x] **AI-08**: Tool generates AI-generated "Purpose" description for each template variable
- [x] **AI-09**: Claude responses use structured JSON output (schema-enforced) so panel descriptions map reliably back to correct panels
- [x] **AI-10**: All Claude API calls wrapped with tenacity retry logic for rate limit (429/529) errors

### Renderer

- [x] **REND-01**: Tool renders header section: dashboard title, AI-generated purpose, data source, refresh rate, time range
- [x] **REND-02**: Tool renders template variables table with Variable, Description, and AI-generated Purpose columns
- [x] **REND-03**: Tool renders panels grouped by row/section with panel number, visualization type, query, and AI descriptions
- [x] **REND-04**: Tool renders "How Panels Relate" section
- [x] **REND-05**: Tool renders "Quick Reference: What to Check During an Incident" section

### CLI

- [x] **CLI-01**: User can run `python describe.py <dashboard.json>` to process a single dashboard and print to stdout
- [x] **CLI-02**: User can run `python describe.py <dashboard.json> -o <output.md>` to save to a file
- [x] **CLI-03**: User can run `python describe.py <directory/> -o <output-dir/>` to process all dashboards in a directory
- [x] **CLI-04**: CLI displays Rich progress output during processing: per-row processing with checkmarks and panel counts
- [x] **CLI-05**: CLI prints summary on completion: dashboard title, panel count, API call count, output path

### Portfolio / Repo Quality

- [x] **PORT-01**: Repo includes 3 sample Kubernetes dashboards under `sample_dashboards/` (k8s-views-global.json, k8s-views-pods.json, k8s-system-api-server.json)
- [x] **PORT-02**: Repo includes pre-generated `output/k8s-views-global-guide.md` viewable without an API key
- [x] **PORT-03**: README includes product story ("Why I Built This"), demo output snippet, how it works, and product learnings
- [x] **PORT-04**: README "Product Learnings" section covers: PromQL accuracy tradeoffs, batching as product design, "when to worry" as highest-value output, template variable documentation gap
- [x] **PORT-05**: Repo includes `.env.example` with `ANTHROPIC_API_KEY=your-key-here`
- [x] **PORT-06**: Repo includes `requirements.txt` with anthropic, click, rich (and supporting libraries)

## v2 Requirements

### Extended Features

- **EXT-01**: Support for LogQL queries (Loki panels) with log-specific descriptions
- **EXT-02**: Caching layer to avoid re-generating descriptions for unchanged panels
- **EXT-03**: Diff mode: compare two versions of a dashboard and explain what changed
- **EXT-04**: Export to HTML with linked navigation between panels
- **EXT-05**: Grafana API integration to fetch dashboards directly (vs JSON file only)

### Dashboard Support

- **DASH-01**: Support for Grafana Scenes-based dashboards (newer format variation)
- **DASH-02**: Support for panel plugins beyond standard types (gauge, timeseries, stat, table, barchart, heatmap)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Web UI | CLI only per spec — keeps scope tight and right tool for job |
| Grafana instance/API integration | Works from exported JSON only — no live instance needed |
| Database or caching | Stateless batch tool |
| PDF generation | Markdown only |
| Interactive mode | Batch document generator by design |
| Per-panel API calls | Too slow and expensive — replaced by row-level batching |
| Real-time streaming output | Not needed for batch documentation tool |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| PARSE-01 | Phase 1 | Complete |
| PARSE-02 | Phase 1 | Complete |
| PARSE-03 | Phase 1 | Complete |
| PARSE-04 | Phase 1 | Complete |
| PARSE-05 | Phase 1 | Complete |
| PARSE-06 | Phase 1 | Complete |
| PARSE-07 | Phase 1 | Complete |
| PARSE-08 | Phase 1 | Complete |
| PARSE-09 | Phase 1 | Complete |
| PARSE-10 | Phase 1 | Complete |
| PARSE-11 | Phase 1 | Complete |
| PARSE-12 | Phase 1 | Complete |
| AI-01 | Phase 2 | Complete |
| AI-02 | Phase 2 | Complete |
| AI-03 | Phase 2 | Complete |
| AI-04 | Phase 2 | Complete |
| AI-05 | Phase 2 | Complete |
| AI-06 | Phase 2 | Complete |
| AI-07 | Phase 2 | Complete |
| AI-08 | Phase 2 | Complete |
| AI-09 | Phase 2 | Complete |
| AI-10 | Phase 2 | Complete |
| REND-01 | Phase 2 | Complete |
| REND-02 | Phase 2 | Complete |
| REND-03 | Phase 2 | Complete |
| REND-04 | Phase 2 | Complete |
| REND-05 | Phase 2 | Complete |
| CLI-01 | Phase 2 | Complete |
| CLI-02 | Phase 2 | Complete |
| CLI-03 | Phase 2 | Complete |
| CLI-04 | Phase 2 | Complete |
| CLI-05 | Phase 2 | Complete |
| PORT-01 | Phase 3 | Complete |
| PORT-02 | Phase 3 | Complete |
| PORT-03 | Phase 3 | Complete |
| PORT-04 | Phase 3 | Complete |
| PORT-05 | Phase 3 | Complete |
| PORT-06 | Phase 3 | Complete |

**Coverage:**
- v1 requirements: 36 total
- Mapped to phases: 36
- Unmapped: 0 ✓

---
*Requirements defined: 2026-03-06*
*Last updated: 2026-03-06 after initial definition*
