# Grafana Dashboard Description Generator — Project Specification

## What This Is

A portfolio project for a PM (AI) role at Grafana Labs. It demonstrates understanding of a key usability gap in Grafana: dashboards are powerful but opaque to newcomers. Grafana Assistant can help users CREATE dashboards via natural language, but the reverse — explaining what an existing dashboard does to a new team member — is equally important and underserved. This tool does that reverse: it reads a real Grafana dashboard JSON and generates human-readable documentation for every panel.

This is NOT a production tool. It's a well-scoped demo using real community dashboards, clean code, a strong README, and thoughtful product framing.

## Tech Stack

- Python 3.11+
- Anthropic Claude API (claude-sonnet-4-20250514)
- CLI interface (use `click` for entry point, `rich` for terminal output)
- No database, no frontend, no Grafana instance needed

## Where to Get Dashboard JSONs

The tool works with real, publicly available Grafana dashboard JSON files. Include 2-3 sample dashboards in the repo under `sample_dashboards/`:

### Primary: Kubernetes dashboards from dotdc/grafana-dashboards-kubernetes

Clone or download from: https://github.com/dotdc/grafana-dashboards-kubernetes

Use these specific files:
- `k8s-views-global.json` — Cluster-wide overview (CPU, memory, pods, network). Good complexity, ~15-20 panels.
- `k8s-views-pods.json` — Pod-level resource view. More granular, shows per-container metrics.
- `k8s-system-api-server.json` — Kubernetes API server monitoring. More specialized, has rate/latency queries.

These are ideal because:
- They're real production dashboards used by thousands of Grafana users
- They contain standard PromQL queries that the AI can meaningfully explain
- They represent Grafana's primary audience (Kubernetes operators / SREs)
- They're well-structured JSON with clear panel titles, varied visualization types, and template variables

### How to download them:

```bash
# Option 1: Direct download
curl -o sample_dashboards/k8s-views-global.json https://raw.githubusercontent.com/dotdc/grafana-dashboards-kubernetes/master/dashboards/k8s-views-global.json
curl -o sample_dashboards/k8s-views-pods.json https://raw.githubusercontent.com/dotdc/grafana-dashboards-kubernetes/master/dashboards/k8s-views-pods.json
curl -o sample_dashboards/k8s-system-api-server.json https://raw.githubusercontent.com/dotdc/grafana-dashboards-kubernetes/master/dashboards/k8s-system-api-server.json

# Option 2: Download Node Exporter Full from Grafana community library
curl -o sample_dashboards/node-exporter-full.json "https://grafana.com/api/dashboards/1860/revisions/37/download"
```

## Core Functionality

### What the tool does:

1. Reads a Grafana dashboard JSON file
2. Parses the JSON structure to extract: dashboard metadata, template variables, rows/panels, each panel's queries (PromQL/LogQL), thresholds, visualization type, and data source
3. Sends panel information to Claude API in batches (NOT one API call per panel — that's too slow and expensive)
4. Generates a structured markdown document with human-readable descriptions

### What the output looks like:

The generated markdown should be a "Dashboard Guide" that a new SRE joining a team could read on day 1 to understand what the dashboard monitors and when to worry.

```markdown
# Dashboard Guide: Kubernetes / Views / Global

**Purpose:** This dashboard provides a cluster-wide overview of Kubernetes resource
utilization, helping operators quickly assess whether the cluster is under resource
pressure and which namespaces are consuming the most capacity.

**Data Source:** Prometheus
**Refresh Rate:** 30s
**Default Time Range:** Last 1 hour

---

## Template Variables

| Variable | Description | Purpose |
|----------|-------------|---------|
| `$datasource` | Prometheus data source selector | Allows switching between Prometheus instances (e.g., prod vs staging) |
| `$cluster` | Cluster name filter | Filters all panels to a specific Kubernetes cluster |
| `$namespace` | Namespace filter | Narrows the view to a specific namespace |

---

## Panels

### Row: CPU

#### 1. CPU Requests Commitment
- **Visualization:** Gauge
- **Query:** `sum(namespace_cpu_requests) / sum(kube_node_status_allocatable{resource="cpu"})`
- **What it shows:** The percentage of total cluster CPU capacity that has been
  requested (reserved) by pods. This is about reservations, not actual usage.
- **When to worry:** Above 85% means the cluster is running low on schedulable CPU.
  New pods may fail to schedule even if actual usage is low. Consider adding nodes
  or reviewing over-requesting workloads.
- **Thresholds:** 0-80% (green), 80-90% (yellow), 90%+ (red)

#### 2. CPU Limits Commitment
- **Visualization:** Gauge
- **Query:** `sum(namespace_cpu_limits) / sum(kube_node_status_allocatable{resource="cpu"})`
- **What it shows:** The percentage of cluster CPU that has been allocated as limits.
  Unlike requests, limits can exceed 100% (overcommit).
- **When to worry:** Over 150% means heavy overcommit — if many pods spike
  simultaneously, they'll be CPU-throttled. Acceptable for dev clusters,
  risky for production.

### Row: Memory

#### 3. Memory Requests Commitment
- **Visualization:** Gauge
- **Query:** `sum(namespace_memory_requests) / sum(kube_node_status_allocatable{resource="memory"})`
- **What it shows:** Percentage of cluster memory reserved by pod requests.
- **When to worry:** Memory overcommit is more dangerous than CPU overcommit because
  exceeding memory limits causes OOM kills (pod termination), not just throttling.
  Keep below 80% in production.

### Row: Network

#### 4. Current Rate of Bytes Received
- **Visualization:** Time series
- **Query:** `sum(irate(container_network_receive_bytes_total{namespace=~"$namespace"}[5m])) by (namespace)`
- **What it shows:** Network ingress per namespace, calculated as a per-second rate
  smoothed over 5-minute windows using irate (instant rate).
- **When to worry:** Sudden spikes may indicate DDoS, runaway data imports, or
  misconfigured service-to-service communication. Compare against baseline.

---

## How Panels Relate to Each Other

The CPU and Memory rows follow the same pattern: Requests Commitment, Limits Commitment,
then actual Usage. Reading them together tells you: Are we overcommitted (requests > capacity)?
Are we oversubscribed (limits >> capacity)? Are we actually stressed (usage approaching requests)?
A cluster can be 90% committed but only 30% utilized — that means workloads are over-requesting.

The Network and Pod rows provide a different angle: if CPU/Memory look fine but pods are
in CrashLoopBackOff or network traffic is anomalous, the issue is likely application-level,
not resource-level.

---

## Quick Reference: What to Check During an Incident

1. **Pod scheduling failures?** → Check CPU/Memory Requests Commitment gauges
2. **Pods being killed?** → Check Memory Usage vs Limits
3. **Slow responses?** → Check CPU throttling (usage near limits) + Network panels
4. **Which namespace is the problem?** → Use the namespace variable dropdown to filter
```

## Implementation Architecture

### Step 1: JSON Parser (`parser/dashboard.py`)

Parse the Grafana dashboard JSON and extract structured data. This is pure Python, no AI involved.

**What to extract from the dashboard root:**
- `title` — dashboard title
- `description` — dashboard description (often empty)
- `tags` — dashboard tags
- `time.from` / `time.to` — default time range
- `refresh` — auto-refresh interval
- `templating.list[]` — template variables (name, type, query, datasource)

**What to extract from each panel:**
- `title` — panel title
- `type` — visualization type (gauge, timeseries, stat, table, barchart, row, text, etc.)
- `description` — panel description (often empty)
- `gridPos` — position/size on the dashboard grid
- `datasource` — data source reference
- `targets[]` — the queries. Each target has:
  - `expr` — the PromQL/LogQL expression (this is the most important field)
  - `legendFormat` — how series are labeled
  - `refId` — reference ID
- `fieldConfig.defaults.thresholds` — threshold definitions (color + value)
- `fieldConfig.defaults.unit` — display unit (percent, bytes, seconds, etc.)
- `fieldConfig.defaults.min` / `max` — value range
- `options` — visualization-specific options

**Handle panel types:**
- `type: "row"` — these are section headers, not data panels. Extract the title as a row/section name.
- `type: "text"` — these are markdown/HTML info panels. Extract the content.
- All other types — these are data panels to be described.

**Handle nested panels:**
Some dashboards use collapsed rows where panels are nested inside `row.panels[]`. Make sure to recurse into these.

**Output:** A list of structured Python objects (dataclasses or dicts) representing the parsed dashboard.

### Step 2: AI Description Generator (`generator/describe.py`)

Send parsed panel data to Claude API and get back descriptions.

**CRITICAL: Batch panels, don't send one at a time.**

Sending 20 individual API calls is slow (~30s+) and expensive. Instead, batch panels by row/section and send 3-8 panels per API call. For a 20-panel dashboard, this means 3-4 API calls total.

**System prompt for the AI:**

```
You are an expert SRE and Grafana specialist. You help new team members understand
existing Grafana dashboards by explaining what each panel monitors, in plain English.

For each panel, provide:
1. "What it shows" — explain the PromQL query in plain language. What metric is being
   tracked? What does the visualization type tell you about how to read it?
2. "When to worry" — based on the metric, thresholds, and common SRE knowledge, when
   should an operator pay attention? What would an anomaly look like?
3. "Thresholds" — if thresholds are defined, explain what each color/level means.

Rules:
- Write for an engineer who knows Linux/Kubernetes basics but is new to this specific
  dashboard and may not know PromQL syntax
- Be specific about the actual query — don't just say "monitors CPU", explain WHAT
  about CPU (requests vs limits vs usage, per-node vs per-namespace, etc.)
- If the query uses functions like rate(), irate(), histogram_quantile(), explain
  what those do in context (e.g., "per-second rate smoothed over 5 minutes")
- If template variables like $namespace appear in the query, explain that these are
  dashboard filters the user can change
- Keep each panel description to 3-5 sentences
- For the dashboard overview, also describe how panels relate to each other
  (e.g., "the CPU and Memory rows follow the same pattern: requests, limits, then usage")
```

**API call structure:**

Each call sends a batch of panels as structured data in the user message:

```python
user_message = f"""
Here is a batch of panels from the Grafana dashboard "{dashboard_title}".
For each panel, generate a description following the format specified.

{json.dumps(panel_batch, indent=2)}
"""
```

Ask Claude to respond in JSON format so you can parse and slot descriptions back into the right panels:

```python
# Expected response format per panel:
{
  "panel_id": 1,
  "what_it_shows": "...",
  "when_to_worry": "...",
  "thresholds_explained": "..."  # null if no thresholds
}
```

### Step 3: Markdown Renderer (`renderer/markdown.py`)

Take the parsed dashboard structure + AI descriptions and render the final markdown document.

**Sections to generate:**
1. **Header** — Dashboard title, purpose (AI-generated overview), data source, refresh rate, time range
2. **Template Variables table** — extracted from JSON, with AI-generated "Purpose" column
3. **Panels by Row** — grouped by row headers, each panel with its description
4. **Panel Relationships** — AI-generated section about how panels connect to each other
5. **Quick Reference** — AI-generated "What to Check During an Incident" cheat sheet based on the panels available

### Step 4: CLI Entry Point (`describe.py`)

```bash
# Basic usage — analyze a single dashboard
python describe.py sample_dashboards/k8s-views-global.json

# Save to file
python describe.py sample_dashboards/k8s-views-global.json -o output/k8s-views-global-guide.md

# Analyze all dashboards in a directory
python describe.py sample_dashboards/ -o output/
```

**CLI behavior:**
- Show a progress indicator while processing (use `rich` Progress or Status)
- Print a summary when done: "Generated guide for 'Kubernetes / Views / Global' — 18 panels documented in 4 API calls"
- If `-o` is not specified, print the markdown to stdout

## Project Structure

```
grafana-dashboard-describer/
├── README.md                          # The most important file
├── describe.py                        # Main CLI entry point
├── parser/
│   ├── __init__.py
│   └── dashboard.py                   # JSON parsing logic
├── generator/
│   ├── __init__.py
│   └── describe.py                    # Claude API integration + batching
├── renderer/
│   ├── __init__.py
│   └── markdown.py                    # Markdown document assembly
├── sample_dashboards/                 # Real dashboards included in repo
│   ├── k8s-views-global.json
│   ├── k8s-views-pods.json
│   └── k8s-system-api-server.json
├── output/                            # Generated guides go here (gitignored except samples)
│   └── k8s-views-global-guide.md      # Pre-generated sample output to show in repo
├── requirements.txt                   # anthropic, click, rich
└── .env.example                       # ANTHROPIC_API_KEY=your-key-here
```

## CLI Output During Execution

```
$ python describe.py sample_dashboards/k8s-views-global.json -o output/

📊 Parsing dashboard: Kubernetes / Views / Global
   Found 18 panels in 5 rows
   Found 3 template variables
   Data source: Prometheus

🤖 Generating descriptions...
   Processing row 1/5: CPU (4 panels)...          ✓
   Processing row 2/5: Memory (4 panels)...       ✓
   Processing row 3/5: Network (3 panels)...      ✓
   Processing row 4/5: Pods (4 panels)...         ✓
   Generating dashboard overview...               ✓
   Generating incident quick reference...         ✓

📝 Writing guide to output/k8s-views-global-guide.md

✅ Done — 18 panels documented in 6 API calls
```

Use `rich` for colors: panel counts in cyan, checkmarks in green, file paths in blue.

## README.md Structure

### Sections:

1. **Title + One-liner**: "Grafana Dashboard Description Generator — Make any Grafana dashboard self-documenting with AI"

2. **Why I Built This** (3-4 sentences): "Grafana Assistant helps users create dashboards from natural language — but the reverse problem is equally important. When a new SRE joins a team, they inherit dozens of dashboards nobody documented. Every panel has a cryptic PromQL query, and the only person who knows what the thresholds mean is the engineer who built it two years ago. This tool generates a complete, human-readable guide from any dashboard JSON — the kind of document every team wishes they had but nobody writes."

3. **Demo** (show a snippet of the generated output for one dashboard — 3-4 panels worth)

4. **How It Works** (brief):
   - Parse dashboard JSON → extract panels, queries, thresholds, variables
   - Batch panels by row → send to Claude API with SRE-focused system prompt
   - Render structured markdown guide with descriptions, relationships, and incident cheatsheet
   - Include a simple flow diagram

5. **Sample Output**: Link to the pre-generated `output/k8s-views-global-guide.md` in the repo. This is the most convincing artifact — someone can open it and immediately see the value.

6. **Quick Start** (4-5 lines)

7. **Product Learnings** — key section:

   - **PromQL explanation quality varies by complexity**: Simple `rate()` and `sum()` queries get near-perfect explanations. Complex queries with nested `histogram_quantile()` or multi-level aggregation sometimes get the aggregation order wrong. In production, this would need a validation layer — perhaps comparing the AI's explanation against a PromQL parser's AST to catch misinterpretations. This is the "accuracy vs coverage" tradeoff that any AI-powered code explanation feature faces.

   - **Batching panels by row is a product design decision, not just an optimization**: Sending panels in row-grouped batches doesn't just save API calls — it gives the AI context about which panels are related. The "How Panels Relate" section only works because the AI sees CPU Requests, CPU Limits, and CPU Usage together and can describe the pattern. Isolated panel descriptions miss the relationships that make a dashboard useful.

   - **The "When to Worry" field is the highest-value output**: Engineers can usually guess what a panel shows from its title. What they can't guess is the operational significance — when does a number become a problem? This requires SRE domain knowledge that the AI brings. In a Grafana Assistant integration, this could power contextual tooltips: hover over any panel → "Here's what this means and when you should investigate."

   - **Template variables are the hidden documentation gap**: Variables like `$namespace` and `$cluster` are obvious to the dashboard creator but confusing to newcomers. Documenting what each variable filters and why it exists is low-effort, high-value context. This could be a lightweight Assistant feature: auto-generate variable descriptions when a dashboard is shared.

8. **Dashboards Used**: Credit the source repos. Note that these are real production dashboards from the Grafana community, not synthetic test data.

9. **Built With**: Python, Claude API, Rich, Click

## Important Implementation Notes

- **Include a pre-generated sample output in the repo.** This is critical. Someone should be able to look at `output/k8s-views-global-guide.md` WITHOUT running the tool or having an API key. It's the proof that the tool works and the output is useful.

- **Handle missing fields gracefully.** Not every panel has thresholds. Not every panel has a description. Some panels have empty `targets[]`. The parser should handle all these cases without crashing, and the AI prompt should note when information is missing ("No thresholds defined — consider adding them for alerting").

- **Respect the JSON structure variations.** Grafana dashboard JSON has evolved across versions. Some dashboards use `panels[]` at the root level (newer format), others use `rows[].panels[]` (older format). Support both.

- **Keep API calls efficient.** For a 20-panel dashboard, aim for 4-6 API calls total (3-4 for panel batches, 1 for the overview/relationships section, 1 for the incident quick reference). Show a progress indicator so the user knows it's working.

- **The generated markdown should be genuinely useful.** This is the most important quality bar. If someone printed out the generated guide and gave it to a new hire, would it actually help them? If the descriptions are too generic ("this panel shows CPU metrics"), the project fails its purpose.

## What NOT to Build

- No web UI — CLI only
- No Grafana instance or API integration — works entirely from exported JSON files
- No database or caching
- No PDF generation — markdown only
- No interactive features — it's a batch document generator
- Don't try to support every Grafana panel type and plugin — focus on standard panels (gauge, timeseries, stat, table, barchart, heatmap). If an exotic plugin panel appears, output "Custom plugin panel — description not available" gracefully.

## Success Criteria

The project is done when:
1. `python describe.py sample_dashboards/k8s-views-global.json` generates a useful, readable markdown guide
2. The pre-generated sample output (`output/k8s-views-global-guide.md`) is included in the repo and is genuinely helpful
3. The CLI output is clean with progress indicators
4. The README tells a compelling product story about dashboard documentation as a gap
5. A PM or engineer at Grafana could look at the sample output and think "I wish we had this for our internal dashboards"
