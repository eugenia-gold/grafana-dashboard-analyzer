---
phase: 2
slug: ai-generation-renderer-and-cli
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-06
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pytest.ini or pyproject.toml (Wave 0 installs if missing) |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 2-01-01 | 01 | 0 | AI-01 | unit | `pytest tests/test_ai_client.py -x -q` | ❌ W0 | ⬜ pending |
| 2-01-02 | 01 | 1 | AI-02 | manual | manual-only (see Manual-Only Verifications) | — | ⬜ pending |
| 2-01-03 | 01 | 1 | AI-03 | manual | manual-only (see Manual-Only Verifications) | — | ⬜ pending |
| 2-01-04 | 01 | 1 | AI-04 | manual | manual-only (see Manual-Only Verifications) | — | ⬜ pending |
| 2-01-05 | 01 | 1 | AI-05 | manual | manual-only (see Manual-Only Verifications) | — | ⬜ pending |
| 2-01-06 | 01 | 1 | AI-06 | manual | manual-only (see Manual-Only Verifications) | — | ⬜ pending |
| 2-01-07 | 01 | 2 | AI-07 | manual | manual-only (see Manual-Only Verifications) | — | ⬜ pending |
| 2-01-08 | 01 | 2 | AI-08 | manual | manual-only (see Manual-Only Verifications) | — | ⬜ pending |
| 2-01-09 | 01 | 2 | AI-09 | unit | `pytest tests/test_ai_client.py::test_panel_id_key -x -q` | ❌ W0 | ⬜ pending |
| 2-01-10 | 01 | 2 | AI-10 | unit | `pytest tests/test_ai_client.py::test_prompt -x -q` | ❌ W0 | ⬜ pending |
| 2-02-01 | 02 | 1 | REND-01 | unit | `pytest tests/test_renderer.py -x -q` | ❌ W0 | ⬜ pending |
| 2-02-02 | 02 | 1 | REND-02 | unit | `pytest tests/test_renderer.py -x -q` | ❌ W0 | ⬜ pending |
| 2-02-03 | 02 | 1 | REND-03 | unit | `pytest tests/test_renderer.py -x -q` | ❌ W0 | ⬜ pending |
| 2-02-04 | 02 | 1 | REND-04 | unit | `pytest tests/test_renderer.py -x -q` | ❌ W0 | ⬜ pending |
| 2-02-05 | 02 | 1 | REND-05 | unit | `pytest tests/test_renderer.py -x -q` | ❌ W0 | ⬜ pending |
| 2-03-01 | 03 | 1 | CLI-01 | integration | `pytest tests/test_cli.py -x -q` | ❌ W0 | ⬜ pending |
| 2-03-02 | 03 | 1 | CLI-02 | integration | `pytest tests/test_cli.py -x -q` | ❌ W0 | ⬜ pending |
| 2-03-03 | 03 | 1 | CLI-03 | integration | `pytest tests/test_cli.py::test_directory_output -x -q` | ❌ W0 | ⬜ pending |
| 2-03-04 | 03 | 2 | CLI-04 | integration | `pytest tests/test_cli.py::test_progress_on_stderr -x -q` | ❌ W0 | ⬜ pending |
| 2-03-05 | 03 | 2 | CLI-05 | integration | `pytest tests/test_cli.py::test_summary_output -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_ai_client.py` — stubs for AI-01, AI-09, AI-10
- [ ] `tests/test_renderer.py` — stubs for REND-01 through REND-05
- [ ] `tests/test_cli.py` — stubs for CLI-01 through CLI-05
- [ ] `tests/conftest.py` — shared fixtures (sample DashboardModel, mock Anthropic client)
- [ ] `pytest` install — if not already present

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Rich progress display renders correctly in terminal | CLI-03 | Terminal rendering can't be fully asserted in pytest | Run `python describe.py tests/fixtures/sample_dashboard.json` and visually confirm per-row progress bars appear |
| Output is clean for piping (no progress in stdout) | CLI-01 | Requires TTY vs pipe detection | Run `python describe.py tests/fixtures/sample_dashboard.json > /tmp/out.md` and confirm no Rich escape codes in `/tmp/out.md` |
| AI batching splits rows with >8 panels correctly | AI-02 | Requires live API key; batching behavior observable in logs | Run with a dashboard containing a row with 9+ panels and confirm per-batch progress output in stderr |
| Parallel row processing produces correct output | AI-03 | Output ordering is non-deterministic; requires visual check | Run with multi-row dashboard and confirm all rows appear in output |
| Batch size configurable / respects limits | AI-04 | Config integration requires runtime inspection | Check describe.py invocation with debug logging if implemented |
| Token budget per batch respected | AI-05 | Token counts only available from API response metadata | Confirm via API response logging if debug mode available |
| API call count matches expected formula | AI-06 | Count depends on actual chunking at runtime | Read completion summary on stderr and confirm count matches (1 overview + N row batches + 1 quick ref) |
| SDK version compatibility | AI-07 | Requires specific anthropic SDK version installed | Run `python -c "import anthropic; print(anthropic.__version__)"` and confirm >=0.49.0 |
| Parsed output uses .parsed_output not .content | AI-08 | Requires live API call to exercise code path | Run with real API key and confirm no AttributeError in stderr |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
