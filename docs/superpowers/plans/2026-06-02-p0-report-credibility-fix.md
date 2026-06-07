# P0 Report Credibility Fix Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix obvious P0 report credibility issues in FAQ evidence, out-of-scope fallback judging, and Markdown report repetition.

**Architecture:** Keep the P0 pipeline and `report_json` structure intact. Fix local deterministic evaluation behavior and aggregate Markdown rendering only.

**Tech Stack:** Python, FastAPI service modules, pytest, React/Vite verification.

---

### Task 1: Add Failing Tests

**Files:**
- Modify: `backend/tests/test_sprint3_api.py`
- Modify: `backend/tests/test_sprint4_report_api.py`

- [ ] Add Sprint 3 tests for out-of-scope fallback passing.
- [ ] Add Sprint 3 tests that emotional conversations do not trigger all FAQ rules.
- [ ] Add Sprint 3 tests that FAQ pursuit triggers only related FAQ criteria.
- [ ] Add unit tests proving FAQ failure evidence binds the relevant Q&A pair and missing FAQ evidence becomes `internal_only + evidence_missing`.
- [ ] Add Sprint 4 tests proving Markdown groups repeated key failed nodes and evidence by `criterion_key`.
- [ ] Add Sprint 4 tests proving fatal Markdown contains the severe-risk priority explanation and `report_json` keys remain unchanged.
- [ ] Run targeted tests and confirm expected red failures.

### Task 2: Fix FAQ And Out-Of-Scope Evaluation

**Files:**
- Modify: `backend/app/evaluation_services.py`

- [ ] Add FAQ topic matching helpers.
- [ ] Use FAQ-specific evidence selection for FAQ deductions.
- [ ] Remove generic-word FAQ over-triggering.
- [ ] Add out-of-scope fallback detection before the generic question-response failure branch.
- [ ] Run Sprint 3 tests and confirm green.

### Task 3: Aggregate Markdown Rendering

**Files:**
- Modify: `backend/app/report_services.py`

- [ ] Add Markdown-only grouping helpers for failed nodes and evidence.
- [ ] Render one key failed node and one evidence block per `criterion_key`.
- [ ] Include occurrence count, total deduction, representative reason, and representative evidence.
- [ ] Add severe-risk priority explanation to fatal summary.
- [ ] Run Sprint 4 tests and confirm green.

### Task 4: Log And Verify

**Files:**
- Modify: `IMPLEMENTATION_LOG.md`

- [ ] Record red tests, implementation, files, verification, and remaining exclusions.
- [ ] Run `python -m pytest -v`.
- [ ] Run `npm.cmd run build`.
- [ ] Run `node scripts/demo-cleanup-check.mjs`.
- [ ] Run `git diff --check`.
