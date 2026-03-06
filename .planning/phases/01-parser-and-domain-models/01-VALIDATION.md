---
phase: 1
slug: parser-and-domain-models
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-06
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x+ |
| **Config file** | pytest.ini or pyproject.toml — Wave 0 installs |
| **Quick run command** | `pytest tests/test_parser.py -x -q` |
| **Full suite command** | `pytest tests/ -q` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_parser.py -x -q`
- **After every plan wave:** Run `pytest tests/ -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 1-01-01 | 01 | 0 | PARSE-01, PARSE-02 | unit | `pytest tests/test_parser.py -x -q` | ❌ W0 | ⬜ pending |
| 1-01-02 | 01 | 1 | PARSE-01 | unit | `pytest tests/test_parser.py::test_parse_modern_format -x -q` | ❌ W0 | ⬜ pending |
| 1-01-03 | 01 | 1 | PARSE-02 | unit | `pytest tests/test_parser.py::test_parse_legacy_format -x -q` | ❌ W0 | ⬜ pending |
| 1-01-04 | 01 | 1 | PARSE-03 | unit | `pytest tests/test_parser.py::test_collapsed_rows -x -q` | ❌ W0 | ⬜ pending |
| 1-01-05 | 01 | 1 | PARSE-04 | unit | `pytest tests/test_parser.py::test_dashboard_metadata -x -q` | ❌ W0 | ⬜ pending |
| 1-01-06 | 01 | 1 | PARSE-05 | unit | `pytest tests/test_parser.py::test_template_variables -x -q` | ❌ W0 | ⬜ pending |
| 1-01-07 | 01 | 1 | PARSE-06, PARSE-07 | unit | `pytest tests/test_parser.py::test_panel_fields -x -q` | ❌ W0 | ⬜ pending |
| 1-01-08 | 01 | 1 | PARSE-08 | unit | `pytest tests/test_parser.py::test_thresholds -x -q` | ❌ W0 | ⬜ pending |
| 1-01-09 | 01 | 1 | PARSE-09 | unit | `pytest tests/test_parser.py::test_datasource_normalization -x -q` | ❌ W0 | ⬜ pending |
| 1-01-10 | 01 | 1 | PARSE-10 | unit | `pytest tests/test_parser.py::test_missing_fields -x -q` | ❌ W0 | ⬜ pending |
| 1-01-11 | 01 | 1 | PARSE-11, PARSE-12 | unit | `pytest tests/test_parser.py::test_unsupported_panels -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_parser.py` — stubs for PARSE-01 through PARSE-12
- [ ] `tests/conftest.py` — shared fixtures (sample dashboard dicts, collapsed-row fixture, legacy-format fixture)
- [ ] `tests/fixtures/` — sample Grafana JSON files (modern, legacy, collapsed-rows, missing-fields)
- [ ] `pytest` — install if not present (`pip install pytest`)
- [ ] `pydantic>=2.0` — install if not present

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Parser silent — no console output | PARSE-12 | No stdout assert in pytest by default | Run `python -c "from parser import parse_dashboard; ..."` and verify no output |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
