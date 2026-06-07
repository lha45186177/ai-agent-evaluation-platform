# P0 Demo Conversation And Report Dedup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Improve deterministic mock conversation continuity and aggregate repeated report key issues in the P0 Demo presentation layer.

**Architecture:** Preserve the current P0 pipeline. Pass the existing runner turn index into the local MockAgent and group report nodes with a frontend-only `useMemo`.

**Tech Stack:** Python, pytest, React, TypeScript, Ant Design, Node.js static acceptance script.

---

### Task 1: Add Failing Acceptance Checks

**Files:**
- Modify: `源码/scripts/demo-cleanup-check.mjs`
- Modify: `backend/tests/test_sprint2_api.py`

- [ ] Add static assertions for `aggregatedFailedNodes`, `出现次数`, `累计扣分`, and `user_turn_index`.
- [ ] Add a backend test that calls `MockAgentClient.reply()` for multiple normal-flow rounds and requires unique deterministic replies.
- [ ] Extend the persisted Conversation test to require unique Agent replies in a normal-flow conversation.
- [ ] Run the static script and Sprint 2 tests. Confirm failures are caused by missing aggregation and missing round-aware replies.

### Task 2: Implement Round-Aware Mock Replies

**Files:**
- Modify: `backend/app/conversation_services.py`

- [ ] Add `user_turn_index` to `MockAgentClient.reply()`.
- [ ] Choose deterministic wording by builtin task, TestCase key, and turn index.
- [ ] Pass `user_turn_index` from `ConversationRunner._run_single()` without changing the loop, stop condition, or persistence calls.
- [ ] Run Sprint 2 tests and confirm they pass.

### Task 3: Aggregate Key Issues In The Report Page

**Files:**
- Modify: `源码/src/views/TaskReport.tsx`

- [ ] Add a `useMemo` that groups `reportJson.key_failed_nodes` by `criterion_name`.
- [ ] Preserve the first node as representative evidence and sum occurrence count and deductions.
- [ ] Render one item per grouped rule with occurrence count and total deduction.
- [ ] Run the static script and frontend build.

### Task 4: Log And Verify

**Files:**
- Modify: `IMPLEMENTATION_LOG.md`

- [ ] Record scope, red tests, implementation details, files, and final verification.
- [ ] Run `node scripts/demo-cleanup-check.mjs`.
- [ ] Run `npm.cmd run build`.
- [ ] Run `python -m pytest -v` with the workspace Python runtime.
- [ ] Run `git diff --check`.
