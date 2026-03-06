# Grafana Dashboard Describer

A CLI tool that reads Grafana dashboard JSON and generates a structured markdown guide
explaining every panel — what it monitors, when to worry, and how panels relate — so new
SREs can understand a dashboard on day one without knowing PromQL.

---

## Demo Output

The following is an excerpt from the generated guide for the Kubernetes / Views / Pods dashboard.
Full output: `output/k8s-views-global-guide.md`

```markdown
## Resources

### How Panels Relate

The four gauge panels give instant aggregate health signals across all selected pods: CPU vs
requests, CPU vs limits, RAM vs requests, and RAM vs limits. When any gauge turns yellow or
red, the 'Resources by container' table identifies which specific containers are responsible by
showing raw allocated versus consumed values side by side. The two percentage time series then
reveal the historical trend — whether the problem is new, growing, or periodic — while the raw
CPU time series provides absolute consumption context to distinguish whether a high-percentage
alarm is due to genuine heavy load or simply under-configured requests/limits.

### Panel 39: Total pod CPU Requests usage
**Type:** gauge
**Query:** `sum(rate(container_cpu_usage_seconds_total{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}[$__rate_interval])) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="cpu", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows the percentage of CPU actually consumed by all selected pods combined,
divided by the total CPU cores they have requested. A value of 0.5 means the pods are using 50%
of their requested CPU allocation.

**When to Worry:** Investigate at 60% (yellow): pods are consuming most of their requested CPU
and may soon be throttled or unable to handle load spikes. At 75% (red) the pods are critically
close to exhausting their CPU requests; consider increasing requests or scaling out.

**Thresholds:** Green below 60%: healthy headroom. Yellow at 60%: elevated usage, monitor
closely. Red at 75%: critical — pods are nearly at their requested CPU ceiling.

---

### Panel 40: Total pod RAM Requests usage
**Type:** gauge
**Query:** `sum(container_memory_working_set_bytes{namespace="$namespace", pod=~"$pod", image!="", cluster="$cluster"}) / sum(kube_pod_container_resource_requests{namespace="$namespace", pod=~"$pod", resource="memory", job=~"$job", cluster="$cluster"})`

**What It Shows:** Shows what percentage of requested memory is actually being used, measured
as the working set bytes of all selected pods divided by their total memory requests.

**When to Worry:** At 80% (yellow) pods are consuming most of the memory they asked for —
review whether requests are appropriately sized. At 99% (red) pods are nearly out of their
requested memory budget; OOMKill risk is very high and immediate action is needed.

**Thresholds:** Blue below 80%: normal operation. Yellow at 80%: high memory pressure relative
to requests. Red at 99%: critical — pods are on the verge of being OOM-killed.
```

---

## Why I Built This

New SREs joining a team spend hours in front of Grafana dashboards that were built by people
who left months ago. The panels have names like "cAdvisor — CPU throttle" and queries like
`rate(container_cpu_cfs_throttled_seconds_total[5m])`. There is rarely any documentation
explaining what "throttled" means operationally, what threshold should trigger concern, or how
this panel relates to the one next to it. The result is that every new engineer re-derives this
understanding from scratch, usually during an incident.

Grafana provides a panel description field, but in practice it is almost always empty. Writing
descriptions by hand is tedious enough that it never happens — and when it does, the descriptions
are often too generic to be useful ("Shows CPU usage"). What engineers actually need is not a
description of what PromQL does, but guidance on what action to take when the value changes.

This tool bridges that gap. It reads the dashboard JSON, extracts every panel's query, title, and
threshold configuration, and sends them to Claude in batches grouped by dashboard row. The model
generates "when to worry" guidance grounded in the actual threshold values configured in Grafana
— not generic advice, but threshold-specific operational guidance. The result is a markdown guide
a new SRE can read in fifteen minutes and use immediately.

The key product decision was making the generated guide evaluable without running the tool. A
reviewer with no API key can open `output/k8s-views-global-guide.md` and judge whether the
descriptions are accurate and useful. That constraint shaped every other design choice: the output
format is plain markdown, the guide is committed to the repo, and the structure is optimized for
reading, not for machine parsing.

---

## How It Works

**1. Parser** — Reads Grafana dashboard JSON and normalizes it into a typed domain model. Handles
all three Grafana layout formats: modern `panels[]` (all panels in one flat array with `gridPos`),
legacy `rows[]` (panels nested inside row objects), and collapsed rows (rows with `collapsed: true`
whose panels are embedded in the row object rather than the top-level array). Panel queries,
threshold configurations, and template variables are all extracted.

**2. AI batching** — Panels are grouped by their parent row and sent to Claude in batches of
3–8 panels per API call. Batching by row is a product decision: sibling panels share context
(same data source, related metrics), which enables the "How Panels Relate" section. A 20-panel
dashboard uses 4–6 API calls, not 20. Each call receives the full PromQL expression for every
panel in the batch, which grounds the model's descriptions in the actual query rather than the
panel title.

**3. Renderer** — Converts structured Pydantic response objects into a consistent markdown
document. Each panel section contains "What It Shows", "When to Worry", and "Thresholds" fields.
Row sections open with "How Panels Relate" prose. The guide closes with a Quick Reference
checklist for incident response. No post-processing heuristics — the renderer is a pure function
from domain model + AI responses to markdown string.

---

## Quick Start

```bash
git clone <repo-url>
cd dashboard-describer
pip install -r requirements.txt
cp .env.example .env
# Edit .env: add your Anthropic API key (ANTHROPIC_API_KEY=sk-ant-...)
python describe.py sample_dashboards/k8s-views-global.json -o output/my-guide.md
```

To view pre-generated output without an API key: see `output/k8s-views-global-guide.md`

---

## Product Learnings

### PromQL Accuracy Tradeoffs

Claude generates accurate plain-language descriptions of PromQL queries, but metric name
hallucination is a real risk. A panel titled "CPU Usage" could plausibly be measuring a dozen
different things depending on the exporter. Including the raw PromQL expression in every batch
prompt grounds the model in the actual query — without this, descriptions drift toward generic
summaries based on panel titles alone, which is no better than what an engineer could infer from
Grafana's own interface.

### Batching as a Product Design Decision

Row-level batching (3–8 panels per call) was a product decision, not a performance optimization.
Seeing sibling panels in a single context window enables the "How Panels Relate" section — the
model can identify cross-panel patterns like "Panel A shows the average while Panel B shows the
p99, so they should be read together during latency investigations." Per-panel calls would have
been simpler to implement but would have produced worse output: each panel would be described in
isolation, losing the relational context that makes the guide useful.

### "When to Worry" as the Highest-Value Output

Panel titles and PromQL expressions are already visible in Grafana's own interface. The "when to
worry" guidance — threshold-based, operationally specific, written for someone mid-incident — is
the gap the tool fills. Every design decision was evaluated against whether it improved this
section. That is why the parser extracts Grafana's configured threshold values (color-to-value
mappings) and includes them in every batch prompt: the model's guidance should be anchored to the
same thresholds the panel's author considered significant.

### Template Variable Documentation Gap

Grafana dashboards include template variables — namespace selectors, cluster filters, time window
controls — that scope all panels in the dashboard. These variables have no description field in
the Grafana data model. Generating AI descriptions for each variable (what it filters, what the
default value means, which panels it affects) was a small addition with disproportionate value for
new team members trying to understand dashboard scope. It is often the first question someone asks:
"what does this `namespace` dropdown actually filter?"

---

## Requirements

- Python 3.11+
- Anthropic API key (Claude claude-sonnet-4-20250514 or later)
- Install: `pip install -r requirements.txt`
- Set `ANTHROPIC_API_KEY` in `.env` (copy from `.env.example`)
