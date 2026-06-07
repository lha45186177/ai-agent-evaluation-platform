# Sprint 1 Core TaskSpec Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the Sprint 1 P0 task creation, built-in TaskSpec parsing, criterion generation, persistence, and frontend display flow.

**Architecture:** Keep the current React/Vite frontend in `源码/` and add a separate `backend/` FastAPI service. Use SQLAlchemy ORM with portable types and Alembic migrations, defaulting to SQLite through `DATABASE_URL`.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic, Pydantic, pytest, React, TypeScript, Vite, Axios, Ant Design

---

### Task 1: Backend Contract Tests

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_sprint1_api.py`

- [ ] Add pytest fixtures for an isolated SQLite database and FastAPI test client.
- [ ] Add failing tests for listing built-ins, creating both built-in tasks, generating TaskSpec and criteria, rejecting pasted text parsing, and confirming TaskSpec.
- [ ] Run `pytest tests/test_sprint1_api.py -v` and verify collection fails because backend modules do not exist.

### Task 2: FastAPI Configuration And ORM

**Files:**
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/app/database.py`
- Create: `backend/app/models.py`
- Create: `backend/app/schemas.py`
- Create: `backend/app/errors.py`

- [ ] Implement environment-driven `DATABASE_URL` with `sqlite:///./dev.db` default.
- [ ] Implement portable SQLAlchemy ORM models for the three Sprint 1 tables.
- [ ] Add request and response schemas plus domain error handling.

### Task 3: Built-In Task Parsing And Criterion Generation

**Files:**
- Create: `backend/app/builtin_tasks.py`
- Create: `backend/app/services.py`

- [ ] Add the two structured built-in task templates.
- [ ] Implement `TaskSpecParser` built-in branch and explicit pasted-text error.
- [ ] Implement `EvaluationCriterionGenerator` for flow, FAQ, constraint, and fatal rules.
- [ ] Implement task creation, TaskSpec generation, TaskSpec retrieval, confirmation, and criteria retrieval services.

### Task 4: API Router And Application

**Files:**
- Create: `backend/app/api.py`
- Create: `backend/app/main.py`

- [ ] Add all eight Sprint 1 endpoints under `/api/v1`.
- [ ] Add CORS support for the local Vite frontend.
- [ ] Run `pytest tests/test_sprint1_api.py -v` and verify all API tests pass.

### Task 5: Alembic Migration

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako`
- Create: `backend/alembic/versions/20260601_0001_sprint1_core_tables.py`

- [ ] Configure Alembic to read application metadata and `DATABASE_URL`.
- [ ] Add the initial migration for the three Sprint 1 tables.
- [ ] Run `alembic upgrade head` against a fresh database and inspect the created tables.

### Task 6: Frontend API And P0 Routes

**Files:**
- Modify: `源码/vite.config.ts`
- Modify: `源码/src/api/request.ts`
- Modify: `源码/src/api/taskApi.ts`
- Modify: `源码/src/router/index.tsx`
- Create: `源码/src/views/TaskReportPlaceholder.tsx`

- [ ] Proxy `/api` to the local FastAPI service in Vite.
- [ ] Replace mock task API calls with Sprint 1 REST calls.
- [ ] Add `/tasks/:id/report`.

### Task 7: Frontend Task List And Creation Flow

**Files:**
- Modify: `源码/src/views/TaskList.tsx`
- Modify: `源码/src/views/TaskCreate.tsx`
- Modify: `源码/src/views/TaskRun.tsx`

- [ ] Load the real task list from the backend.
- [ ] Implement create, generate, display TaskSpec, display criteria, and confirm actions.
- [ ] Show the pasted-text parser deferral message without fake results.
- [ ] Replace runtime mock presentation with the Sprint 2 placeholder.

### Task 8: Verification

**Files:**
- Modify: `backend/README.md`

- [ ] Run `pytest tests/test_sprint1_api.py -v`.
- [ ] Run Alembic upgrade against a clean SQLite file and inspect tables.
- [ ] Run `npm.cmd run build`.
- [ ] Document initialization, startup, schema fields, endpoints, and manual Sprint 1 verification steps.

