# Sprint 1 Core TaskSpec Design

## Scope

Implement only Sprint 1 of the P0 plan while preserving the existing React/Vite/TypeScript frontend. Add a separate FastAPI backend with SQLAlchemy ORM, Alembic migrations, and pytest coverage.

Do not implement TestCase, Conversation, CheckResult, EvidenceItem, report generation, Excel upload, PDF export, model configuration, model comparison, automatic scoring, ASR, dialing, ticketing, or manual review.

## Architecture

The frontend remains in `源码/` and calls a new REST backend in `backend/`. The backend uses FastAPI routers, SQLAlchemy ORM models, small service classes, and Alembic migrations. `DATABASE_URL` controls the connection and defaults to `sqlite:///./dev.db`; ORM code uses portable SQLAlchemy types so the project can later migrate to PostgreSQL.

Sprint 1 stores only:

1. `evaluation_tasks`
2. `task_specs`
3. `evaluation_criteria`

UUID values are represented as strings at the storage layer but generated and treated as UUID identifiers by the application.

## Backend Behavior

Expose:

```text
GET  /api/v1/builtin-tasks
POST /api/v1/evaluation-tasks
GET  /api/v1/evaluation-tasks
GET  /api/v1/evaluation-tasks/{task_id}
POST /api/v1/evaluation-tasks/{task_id}/task-spec
GET  /api/v1/evaluation-tasks/{task_id}/task-spec
POST /api/v1/evaluation-tasks/{task_id}/task-spec/confirm
GET  /api/v1/evaluation-tasks/{task_id}/criteria
```

Creating a built-in task saves its structured source instruction and sets task status to `created`. Generating a TaskSpec loads the selected built-in template, saves a `task_specs` row, synchronously generates `evaluation_criteria`, and updates task status to `criteria_generated`.

Creating a `pasted_text` task saves `raw_instruction` and status `created`. Generating its TaskSpec returns:

```json
{
  "error": {
    "code": "PASTED_TEXT_PARSER_NOT_IMPLEMENTED",
    "message": "当前 Sprint 仅支持内置任务结构化解析，粘贴文本解析将在后续 Sprint 实现",
    "details": {}
  }
}
```

No fake TaskSpec or criteria are created.

Confirming a TaskSpec sets the TaskSpec status to `confirmed` and records `confirmed_at`. Task status remains `criteria_generated` because Sprint 2 state transitions are out of scope.

## Database Schema

### evaluation_tasks

- `id`: UUID-semantic string primary key
- `name`: task display name
- `source_type`: `builtin` or `pasted_text`
- `builtin_key`: nullable built-in template key
- `raw_instruction`: source instruction text
- `status`: task state, initially `created`
- `created_at`, `updated_at`: timestamps

### task_specs

- `id`: UUID-semantic string primary key
- `task_id`: foreign key to `evaluation_tasks`
- `version`: integer version
- `role`, `goal`: structured task metadata
- `flow_nodes`, `knowledge_points`, `constraints`, `fatal_rules`, `ending_conditions`: SQLAlchemy JSON fields
- `raw_spec`: complete portable JSON representation
- `status`: `draft` or `confirmed`
- `validation_errors`: nullable SQLAlchemy JSON field
- `confirmed_at`: nullable timestamp
- `created_at`, `updated_at`: timestamps

### evaluation_criteria

- `id`: UUID-semantic string primary key
- `task_id`: foreign key to `evaluation_tasks`
- `task_spec_id`: foreign key to `task_specs`
- `criterion_key`, `name`, `category`, `description`
- `required`, `score_dimension`, `judge_method`, `pass_condition`
- `trigger_condition`: nullable trigger text
- `weight`, `severity`, `evidence_required`
- `created_at`: timestamp

## Frontend Behavior

Keep the current application shell. Use these P0 routes:

```text
/tasks
/tasks/new
/tasks/:id/run
/tasks/:id/report
```

`/tasks` reads the real backend task list. `/tasks/new` supports source selection, task creation, TaskSpec generation, TaskSpec and criteria display, and TaskSpec confirmation. For `pasted_text`, show the explicit deferred-parser message from the backend.

`/tasks/:id/run` is a Sprint 2 placeholder. `/tasks/:id/report` is a Sprint 4 placeholder. Existing mock runtime and report components may remain in the repository but are no longer used to present fake runtime results.

## Error Handling

Backend domain errors use:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Readable message",
    "details": {}
  }
}
```

The frontend extracts this message and displays it with Ant Design `message.error`.

## Verification

- Run Alembic upgrade against a fresh SQLite database.
- Run pytest API coverage for both built-in templates, pasted text rejection, and confirmation.
- Run frontend TypeScript build.
- Manually create both built-in tasks and verify TaskSpec plus criteria display in `/tasks/new`.

