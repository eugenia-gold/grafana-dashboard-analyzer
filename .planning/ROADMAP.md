# Roadmap: Grafana Dashboard Description Generator

## Overview

Build a Python CLI tool in three phases: first a reliable parser that handles all Grafana JSON formats, then the full AI generation pipeline with CLI and Rich progress output, then the portfolio artifacts (sample output, README) that make this project credible to reviewers without an API key.

## Phases

- [x] **Phase 1: Parser and Domain Models** - Reliable extraction of all panel data from any Grafana dashboard JSON (completed 2026-03-06)
- [ ] **Phase 2: AI Generation, Renderer, and CLI** - Full pipeline from JSON input to structured markdown guide with working CLI
- [x] **Phase 3: Portfolio Artifacts** - Pre-generated sample output and polished README with product story (completed 2026-03-06)

## Phase Details

### Phase 1: Parser and Domain Models
**Goal**: A new SRE's dashboard JSON is fully and correctly parsed into structured data that every downstream layer can consume
**Depends on**: Nothing (first phase)
**Requirements**: PARSE-01, PARSE-02, PARSE-03, PARSE-04, PARSE-05, PARSE-06, PARSE-07, PARSE-08, PARSE-09, PARSE-10, PARSE-11, PARSE-12
**Success Criteria** (what must be TRUE):
  1. Running the parser against all three sample Kubernetes dashboards produces zero crashes and zero silently dropped panels
  2. Panels inside collapsed rows appear in parser output alongside top-level panels — none are missing
  3. Dashboards with missing thresholds, empty targets, or string-format datasources parse without KeyError or AttributeError
  4. Parser correctly identifies and skips `type: "row"` and `type: "text"` panels, and returns a graceful fallback message for unsupported panel types
**Plans**: 3 plans

Plans:
- [ ] 01-01-PLAN.md — Test scaffold: fixtures, conftest, 12 test stubs, requirements.txt
- [ ] 01-02-PLAN.md — Domain models: all Pydantic v2 frozen model classes in models.py
- [ ] 01-03-PLAN.md — Parser logic: parse_dashboard() and helpers in parser.py, all 12 tests green

### Phase 2: AI Generation, Renderer, and CLI
**Goal**: A user can run one command and receive a structured markdown guide where every panel has specific, operationally useful descriptions
**Depends on**: Phase 1
**Requirements**: AI-01, AI-02, AI-03, AI-04, AI-05, AI-06, AI-07, AI-08, AI-09, AI-10, REND-01, REND-02, REND-03, REND-04, REND-05, CLI-01, CLI-02, CLI-03, CLI-04, CLI-05
**Success Criteria** (what must be TRUE):
  1. `python describe.py <dashboard.json>` prints a complete markdown guide to stdout with panels grouped by row
  2. Every panel description mentions a specific metric name, threshold value, or concrete action — no generic summaries
  3. A 20-panel dashboard completes in 4–6 total API calls (row-level batching, not one call per panel)
  4. CLI displays Rich progress with per-row status and prints a completion summary with panel count and API call count
  5. Running against a dashboard with no row structure, or a row with >10 panels, does not error or produce a single oversized API call
**Plans**: 4 plans

Plans:
- [ ] 02-01-PLAN.md — Wave 0 scaffolds: test stubs (xfail), conftest fixtures, simple_dashboard.json fixture, requirements.txt updated
- [ ] 02-02-PLAN.md — AI client: Pydantic response schemas, _chunk_row(), prompt builders, AIClient with tenacity retry
- [ ] 02-03-PLAN.md — Renderer: render_guide() pure function producing structured markdown from DashboardModel + AI responses
- [ ] 02-04-PLAN.md — CLI entrypoint: describe.py with Click, Rich progress (stderr), file/directory output modes, .env.example

### Phase 3: Portfolio Artifacts
**Goal**: A reviewer without an API key can open one markdown file and immediately assess the quality of the tool's output
**Depends on**: Phase 2
**Requirements**: PORT-01, PORT-02, PORT-03, PORT-04, PORT-05, PORT-06
**Success Criteria** (what must be TRUE):
  1. `output/k8s-views-global-guide.md` exists in the repo and every panel section contains specific metric names and threshold values
  2. README includes a demo output snippet, a "Why I Built This" product story, and a "Product Learnings" section covering PromQL accuracy tradeoffs and batching as a product design decision
  3. Repo is runnable from a fresh clone: `pip install -r requirements.txt`, copy `.env.example` to `.env`, and the CLI produces output
**Plans**: 3 plans

Plans:
- [ ] 03-01-PLAN.md — Sample dashboards (PORT-01), .env.example (PORT-05), requirements.txt verification (PORT-06)
- [ ] 03-02-PLAN.md — README rewrite with product story and Product Learnings (PORT-03, PORT-04)
- [ ] 03-03-PLAN.md — Generate and commit output/k8s-views-global-guide.md (PORT-02)

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Parser and Domain Models | 3/3 | Complete   | 2026-03-06 |
| 2. AI Generation, Renderer, and CLI | 3/4 | In Progress|  |
| 3. Portfolio Artifacts | 3/3 | Complete   | 2026-03-06 |
