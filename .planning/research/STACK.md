# Stack Research

**Domain:** Python CLI tool — JSON parsing, AI API client, terminal output, markdown generation
**Researched:** 2026-03-06
**Confidence:** HIGH (core stack is prescribed in PROJECT.md; versions verified against PyPI)

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.11+ | Runtime | PROJECT.md constraint. 3.11 brings 10-60% speed improvements and better error messages. 3.12/3.13 are available but 3.11 is the safe LTS target for CI/portfolio reviewers. |
| anthropic | >=0.84.0 | Claude API client | Official Anthropic SDK. PROJECT.md prescribes `claude-sonnet-4-20250514`. SDK 0.84.0 is the current stable release (Feb 2026). Provides sync and async `messages.create`, streaming, and the `anthropic-beta: structured-outputs-2025-11-13` header for guaranteed JSON schema adherence. |
| click | >=8.1.0, <9 | CLI framework | PROJECT.md constraint. Click 8.1+ dropped Python <3.10. `@click.command`, `@click.option`, `@click.argument`, and `@click.pass_context` cover everything this tool needs — single file, directory, stdout/file output modes. Decorator-based API keeps entry points readable. |
| rich | >=14.0.0 | Terminal output | PROJECT.md constraint. Rich 14.x (current: 14.3.3) provides `Progress`, `Panel`, `Table`, `Console`, and `Markdown` render — exactly what panel-by-panel progress bars and summary tables require. Pairs cleanly with click (pass `Console` instance, avoid print()). |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pydantic | >=2.9.0, <3 | Grafana JSON schema modeling + Claude response validation | Use `BaseModel` to represent Grafana panel, target, and threshold structures. `model_validate` parses the raw dashboard dict with graceful handling of missing/extra fields via `model_config = ConfigDict(extra='ignore')`. Also validates Claude JSON responses before slotting descriptions back to panels. |
| python-dotenv | >=1.0.0 | `.env` file loading for `ANTHROPIC_API_KEY` | Use at CLI entry point startup to load env vars from `.env` without requiring the user to export them. Standard pattern for CLI tools with API keys. |
| tenacity | >=9.0.0 | Retry logic for Anthropic API calls | Use for `@retry(stop=stop_after_attempt(3), wait=wait_exponential(...))` on API calls. Anthropic returns 529 overload and 429 rate-limit errors — without retries, these are hard failures for a portfolio demo. |
| pytest | >=8.3.0 | Testing | Use `pytest` with `pytest-mock` for unit tests. Standard Python test runner. No alternatives needed. |
| pytest-mock | >=3.14.0 | Mocking Anthropic API in tests | Mocks `anthropic.Anthropic().messages.create` without hitting the API. Critical for CI — tests must not require a live API key. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| uv | Dependency management, virtual env, packaging | Install via `curl -LsSf https://astral.sh/uv/install.sh`. Use `uv init`, `uv add`, `uv run`. Replaces pip+venv+setuptools. For a portfolio project, `uv` signals current Python toolchain awareness. |
| pyproject.toml | Single-source project config | Define `[project.scripts]` entry point for `dashboard-describer = "dashboard_describer.cli:main"`. Use hatchling as build backend (uv default). |
| ruff | Linting + formatting | Single tool replaces flake8 + black + isort. Zero config for a project this size. `ruff check . --fix && ruff format .` in pre-commit or CI. |

## Installation

```bash
# Install uv if not present
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create project and install dependencies
uv init dashboard-describer
uv add anthropic click rich pydantic python-dotenv tenacity

# Dev dependencies
uv add --dev pytest pytest-mock ruff

# Run CLI
uv run dashboard-describer path/to/dashboard.json
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| anthropic SDK direct | `instructor` library (wraps anthropic for structured outputs) | Use `instructor` if you need automatic Pydantic schema enforcement without writing prompt instructions. For this project, the structured outputs beta header + explicit JSON prompting is sufficient and avoids an extra dependency. |
| pydantic v2 | stdlib `dataclasses` | Use dataclasses if zero deps is a hard constraint. Pydantic is worth the dependency here: `model_validate` handles the messy optional fields in Grafana JSON far more gracefully than manual `dict.get()` chains. |
| tenacity | Custom retry loop | Custom retry is fine for one endpoint. Tenacity is cleaner, well-tested, and signals awareness of production patterns. |
| uv | poetry | Poetry is fine but slower and more opinionated about lockfile format. uv is the clear 2025 standard for new projects. |
| uv | pip + venv | Avoid for new projects — no lockfile, no reproducibility guarantees. |
| pydantic v2 | pydantic v1 | Never use v1 for new projects. v1 is unsupported as of June 2024. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `langchain` / `llama-index` | Heavy abstraction for a single-model, single-endpoint tool. Adds 50+ transitive dependencies, hides the API surface, and signals over-engineering for a simple CLI. | Direct `anthropic` SDK |
| `openai` SDK | Wrong vendor; this project targets Claude specifically. | `anthropic` SDK |
| `argparse` (stdlib) | Click is prescribed and produces better help text, type coercion, and composable commands with less boilerplate. | `click` |
| `typer` | Typer wraps click and adds value in large CLI frameworks. For a single-command tool, it adds a layer without benefit. | `click` directly |
| `json` stdlib for schema validation | `json.loads()` gives you a raw dict; missing fields cause KeyErrors buried in processing logic. | `pydantic` for structured parsing |
| `requests` | Anthropic SDK manages its own HTTP client (httpx). Don't add a second HTTP library. | `anthropic` SDK only |
| `setuptools` / `setup.py` | Legacy packaging. No pyproject.toml-native workflow. | `uv` + `pyproject.toml` |

## Stack Patterns by Variant

**If running in CI without API key (tests):**
- Mock `anthropic.Anthropic` at the class level with `pytest-mock`
- Store fixture JSON in `tests/fixtures/` — use real Grafana dashboard snippets trimmed to 2-3 panels
- Never make live API calls in tests

**If the Anthropic API rate-limits during a large dashboard (>30 panels):**
- `tenacity` handles exponential backoff automatically
- Consider adding `--delay` option to click CLI for manual throttle control
- Row-batching (3-8 panels per call) already reduces total calls — this is the primary mitigation

**If Grafana dashboard JSON uses legacy `rows[]` format (Grafana 5 and earlier):**
- Parse `rows[*].panels` path first, fall back to top-level `panels[]`
- Both formats are common in the wild; the tool must handle both without user flags

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| anthropic >=0.84.0 | Python >=3.9 | SDK requires Python 3.9+; project targets 3.11+, no conflict |
| click >=8.1.0 | Python >=3.10 | Click 8.1 dropped Python <3.10; aligns with Python 3.11+ target |
| rich >=14.0.0 | Python >=3.8 | No conflicts |
| pydantic >=2.9.0 | Python >=3.8 | No conflicts with any other dep |
| anthropic structured-outputs beta | claude-sonnet-4-20250514 and later | Beta header `anthropic-beta: structured-outputs-2025-11-13` only works with Sonnet 4.5+/Opus 4.1+ models per Anthropic docs; `claude-sonnet-4-20250514` predates this. For this project, use explicit JSON-in-prompt instructions + `pydantic` validation instead of the beta structured-outputs header. |

## Sources

- [anthropic PyPI](https://pypi.org/project/anthropic/) — version 0.84.0 confirmed current (Feb 2026)
- [click PyPI / docs](https://click.palletsprojects.com/en/stable/changes/) — version 8.3.1 current, 8.1+ requires Python >=3.10
- [rich PyPI / GitHub](https://github.com/Textualize/rich) — version 14.3.3 current (Feb 2026)
- [pydantic docs](https://docs.pydantic.dev/latest/) — v2.12.5 current
- [Anthropic structured outputs beta](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) — MEDIUM confidence on model version compatibility; use prompt-based JSON enforcement for `claude-sonnet-4-20250514` to be safe
- [uv docs](https://docs.astral.sh/uv/) — recommended build/package manager for new Python projects 2025
- [Python packaging 2025 comparison](https://medium.com/@dynamicy/python-build-backends-in-2025-what-to-use-and-why-uv_build-vs-hatchling-vs-poetry-core-94dd6b92248f) — MEDIUM confidence (Medium article, cross-checked with uv official docs)

---
*Stack research for: Grafana Dashboard Description Generator (Python CLI)*
*Researched: 2026-03-06*
