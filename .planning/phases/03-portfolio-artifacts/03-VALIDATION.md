---
phase: 3
slug: portfolio-artifacts
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-06
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pytest.ini or pyproject.toml |
| **Quick run command** | `pytest tests/ -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 3-01-01 | 01 | 1 | PORT-01 | manual | `ls sample_dashboards/*.json` | ❌ W0 | ⬜ pending |
| 3-01-02 | 01 | 1 | PORT-02 | manual | `ls output/k8s-views-global-guide.md` | ❌ W0 | ⬜ pending |
| 3-01-03 | 01 | 1 | PORT-05 | manual | `cat .env.example` | ❌ W0 | ⬜ pending |
| 3-01-04 | 01 | 1 | PORT-06 | unit | `pytest tests/ -q` | ✅ | ⬜ pending |
| 3-02-01 | 02 | 2 | PORT-03 | manual | review README sections | ✅ | ⬜ pending |
| 3-02-02 | 02 | 2 | PORT-04 | manual | review Product Learnings | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Verify `pytest` is in `requirements.txt`
- [ ] Verify `python-dotenv` is in `requirements.txt` (confirmed missing — must fix for PORT-06)

*Existing infrastructure covers most phase requirements. Wave 0 fixes missing dependency.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| k8s-views-global-guide.md has specific metric names/thresholds in every panel | PORT-02 | Content quality — no automated check | Open file, verify each panel section has PromQL metric name and numeric threshold |
| README demo snippet shows real output | PORT-03 | Visual review | Check snippet matches content from output/k8s-views-global-guide.md |
| Product Learnings covers all 4 sub-topics | PORT-04 | Content completeness | Read learnings section, confirm 4 topics present |
| Fresh clone produces CLI output | PORT-06 | Environment test | Follow README Quick Start on clean Python env |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
