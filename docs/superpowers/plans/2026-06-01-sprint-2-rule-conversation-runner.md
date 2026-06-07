# Sprint 2 Rule Conversation Runner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add deterministic TestCase generation and mock multi-turn Conversation execution on top of the accepted Sprint 1 flow.

**Architecture:** Extend the FastAPI backend with three portable SQLAlchemy ORM models, one Alembic migration, template-driven TestCases, a rule-script UserSimulator, an explicit MockAgentClient, and a persistence-focused ConversationRunner. Replace the frontend run placeholder with a real Sprint 2 page.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic, Pydantic, pytest, React, TypeScript, Vite, Axios, Ant Design

---

### Task 1: Sprint 2 Contract Tests

**Files:**
- Create: `backend/tests/test_sprint2_api.py`

- [ ] Add helpers that create, parse, and confirm a built-in task.
- [ ] Add failing tests for eight generated TestCases, criterion bindings, 24 default Conversations, persisted ConversationTurns, and deterministic TC08 failure injection.
- [ ] Run `python -m pytest tests/test_sprint2_api.py -v` and verify the new endpoints return 404 before implementation.

### Task 2: ORM Models And Migration

**Files:**
- Modify: `backend/app/models.py`
- Create: `backend/alembic/versions/20260601_0002_sprint2_conversation_tables.py`

- [ ] Add portable SQLAlchemy models for `test_cases`, `conversations`, and `conversation_turns`.
- [ ] Add JSON fields for script and expected labels.
- [ ] Add `agent_source`, statuses, failure reason, and timestamps.
- [ ] Add migration revision `20260601_0002`.

### Task 3: Schemas And TestCase Generator

**Files:**
- Modify: `backend/app/schemas.py`
- Create: `backend/app/conversation_services.py`

- [ ] Add TestCase, Conversation, ConversationTurn, generation, and run response schemas.
- [ ] Implement exactly eight deterministic TestCase templates.
- [ ] Resolve template criterion keys to generated criterion UUIDs.
- [ ] Require a confirmed TaskSpec before generation.

### Task 4: Simulator And Runner

**Files:**
- Modify: `backend/app/conversation_services.py`

- [ ] Implement rule-script `UserSimulator`.
- [ ] Implement explicitly labeled deterministic `MockAgentClient`.
- [ ] Implement ConversationRunner with three default runs per TestCase.
- [ ] Persist failed Conversations and continue the batch.
- [ ] Implement debug-only `fail_test_case_key` behavior for the first matching run.

### Task 5: Sprint 2 API

**Files:**
- Modify: `backend/app/api.py`

- [ ] Add the five Sprint 2 endpoints.
- [ ] Run `python -m pytest -v` and verify Sprint 1 plus Sprint 2 tests pass.

### Task 6: Frontend Run Page

**Files:**
- Modify: `源码/src/api/taskApi.ts`
- Create: `源码/src/types/sprint2.ts`
- Modify: `源码/src/views/TaskRun.tsx`

- [ ] Add frontend Sprint 2 API methods and types.
- [ ] Load task, TestCases, and Conversations.
- [ ] Add generate and run buttons.
- [ ] Display TestCase rows, Conversation status, source, failure reason, and complete turns.
- [ ] Keep the report placeholder unchanged.

### Task 7: Verification And Documentation

**Files:**
- Modify: `backend/README.md`

- [ ] Upgrade an existing Sprint 1 database with Alembic.
- [ ] Run full backend pytest.
- [ ] Run HTTP smoke verification for 24 successful Conversations and deterministic TC08 failure.
- [ ] Run `npm.cmd run build`.
- [ ] Document Sprint 2 tables, API, and validation steps.

