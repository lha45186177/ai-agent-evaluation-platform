# P0 Backend

FastAPI backend for the local P0 evaluation loop: task setup, rule-driven multi-turn conversations, automatic evaluation, evidence binding, and Markdown reports.

## Scope

Sprint 1 stores:

1. `evaluation_tasks`
2. `task_specs`
3. `evaluation_criteria`

Sprint 2 adds:

1. `test_cases`
2. `conversations`
3. `conversation_turns`

Sprint 3 adds:

1. `check_results`
2. `evidence_items`
3. `evaluation_results`

Sprint 4 adds:

1. `reports`

P0.5-1 adds a minimal real-model Agent mode without adding database tables. P0.5-2 adds AI-generated TestCases and AI user simulation while reusing the existing JSON fields and keeping the rule-based services as explicit fallbacks. MVP Agent Target Configuration adds `agent_configs` so the tested Agent can be selected per run while the internal evaluation model can still use the backend `MODEL_*` environment variables. MVP Agent Config Management Polish adds edit, archive / unarchive, and safe delete behavior for tested Agent configs; archived configs are hidden from new runs by default, while historical conversations remain intact. MVP Custom Task Instruction Parser adds AI parsing for `pasted_text` tasks without new tables or migrations. MVP Excel Task Import adds `.xlsx` task-pool import for rows containing `任务指令示例`, also without new tables or migrations. Official Excel sample rows id=1 and id=2 reuse deterministic built-in templates during manual standard generation when both id and task keywords match. Other imported Excel rows continue through the AI parser path with stricter prompts and schema normalization for common enum synonyms.

The default local database is SQLite. SQLAlchemy ORM types and Alembic migrations remain portable for a future PostgreSQL migration.

## Setup

```powershell
cd backend
python -m pip install -r requirements.txt
```

Set an optional database URL. When omitted, the backend uses `sqlite:///./dev.db`.

```powershell
$env:DATABASE_URL = 'sqlite:///./dev.db'
```

Optional real-model Agent settings:

```powershell
$env:MODEL_PROVIDER = 'openai_compatible'
$env:MODEL_BASE_URL = 'https://api.example.com/v1'
$env:MODEL_API_KEY = 'your-server-side-key'
$env:MODEL_NAME = 'your-model-name'
```

`MODEL_API_KEY` is read only by the backend process. It is not stored in the database and is never returned by status or test APIs.

The same internal `MODEL_*` settings are used for:

1. AI custom task instruction parsing.
2. AI EvaluationCriterion generation for custom tasks.
3. AI TestCase generation.
4. AI user simulation.

The tested Agent remains a separate runtime configuration selected with `agent_config_id`.

Optional secret used to encrypt stored tested-Agent API keys:

```powershell
$env:AGENT_CONFIG_SECRET = 'replace-with-a-stable-secret'
```

When omitted, local development uses a default local secret. Production deployments should set a stable secret before creating Agent configs.

## Tested Agent Configs

The tested Agent is configured through product APIs and selected at conversation-run time. This is separate from the internal evaluation model used for AI TestCase generation and AI user simulation.

```text
POST /api/v1/agent-configs
GET  /api/v1/agent-configs
GET  /api/v1/agent-configs?include_archived=true
GET  /api/v1/agent-configs/{agent_id}
PATCH /api/v1/agent-configs/{agent_id}
PATCH /api/v1/agent-configs/{agent_id}/archive
PATCH /api/v1/agent-configs/{agent_id}/unarchive
DELETE /api/v1/agent-configs/{agent_id}
POST /api/v1/agent-configs/{agent_id}/test
```

Returned AgentConfig objects expose `api_key_configured: true | false` and never return plaintext API keys or encrypted key material.

`PATCH /api/v1/agent-configs/{agent_id}` supports editing `name`, `base_url`, `model_name`, `api_key`, `system_prompt`, `temperature`, and `timeout_seconds`. If `api_key` is omitted or blank, the existing encrypted secret is preserved. If a new key is provided, only the encrypted secret is updated.

`GET /api/v1/agent-configs` hides archived Agent configs by default. Pass `include_archived=true` to show stopped configs. Archived Agent configs cannot be selected for new `conversations:run` calls; the API returns `AGENT_CONFIG_ARCHIVED`.

`DELETE /api/v1/agent-configs/{agent_id}` physically deletes only Agent configs that have never been used by a historical Conversation. If the Agent has been used, the API returns `AGENT_CONFIG_IN_USE` and keeps all historical conversations, evaluation results, and reports intact. Use archive instead of delete for invalid but historically used Agents.

Run conversations with a selected target Agent:

```json
{
  "agent_source": "real_model",
  "agent_config_id": "agent-config-id",
  "test_case_source": "llm_generated",
  "user_simulator_source": "llm_based",
  "runs_per_case": 1
}
```

## Initialize Database

```powershell
cd backend
python -m alembic upgrade head
```

## Start Backend

```powershell
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

API documentation is available at `http://127.0.0.1:8001/docs`.

## Run Tests

```powershell
cd backend
python -m pytest -v
```

## API

```text
GET  /api/v1/builtin-tasks
POST /api/v1/evaluation-tasks
POST /api/v1/evaluation-tasks/import-excel
GET  /api/v1/evaluation-tasks
GET  /api/v1/evaluation-tasks/{task_id}
POST /api/v1/evaluation-tasks/{task_id}/task-spec
GET  /api/v1/evaluation-tasks/{task_id}/task-spec
POST /api/v1/evaluation-tasks/{task_id}/task-spec/confirm
GET  /api/v1/evaluation-tasks/{task_id}/criteria
GET  /api/v1/model-config/status
POST /api/v1/model-config/test
POST /api/v1/evaluation-tasks/{task_id}/test-cases:generate
GET  /api/v1/evaluation-tasks/{task_id}/test-cases
POST /api/v1/evaluation-tasks/{task_id}/conversations:run
GET  /api/v1/evaluation-tasks/{task_id}/conversations
GET  /api/v1/conversations/{conversation_id}
POST /api/v1/evaluation-tasks/{task_id}/evaluate
GET  /api/v1/evaluation-tasks/{task_id}/evaluation-results
GET  /api/v1/conversations/{conversation_id}/check-results
GET  /api/v1/conversations/{conversation_id}/evidence-items
POST /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report
GET  /api/v1/evaluation-tasks/{task_id}/report/markdown
```

## MVP Custom Task Instruction Parser

`source_type = pasted_text` and `source_type = imported_excel` support generating TaskSpec and EvaluationCriterion from the saved `raw_instruction`.

The backend uses two focused AI services:

1. `AITaskSpecParser`: extracts role, goal, flow nodes, FAQ / knowledge points, constraints, fatal rules, and ending conditions from `raw_instruction`.
2. `AIEvaluationCriterionGenerator`: generates EvaluationCriterion objects from the validated TaskSpec.

Both steps request OpenAI-compatible JSON output, validate the result with JSON Schema, check that user-facing fields contain Chinese content, and retry invalid JSON or invalid schema once. Before schema validation, the parser normalizes common Chinese synonyms for `category`, `severity`, `score_dimension`, and `judge_method`, and safely fills inferable structural fields from the related TaskSpec item. If required user-facing Chinese text is absent, validation still fails. If the retry still fails, the API returns a clear error and does not persist fake `task_specs` or `evaluation_criteria`.

When AI parsing still fails after retry, the backend logs a sanitized stage and validation summary such as `task_spec_json_parse_failed`, `task_spec_schema_validation_failed`, `criteria_json_parse_failed`, `criteria_schema_validation_failed`, `missing_required_field`, `invalid_category`, or `invalid_severity`. Logs can include task id and `source_type`, but do not include API keys or full long prompts.

Error codes:

| Code | Meaning |
|---|---|
| `NEED_MORE_TASK_INFORMATION` | The pasted instruction is too short or lacks enough task information. |
| `TASK_INSTRUCTION_PARSE_FAILED` | The AI output was invalid after retry, or the task could not be safely parsed. |

Built-in tasks still use deterministic templates and do not call the AI parser.

## MVP Excel Task Import

`POST /api/v1/evaluation-tasks/import-excel` accepts `multipart/form-data` with one `.xlsx` file field named `file`.

Required column:

| Column | Description |
|---|---|
| `任务指令示例` | Full outbound / customer-service / notification task instruction. |

Optional column:

| Column | Description |
|---|---|
| `id` | Source row identifier. When present, the created task name is `Excel任务-{id}`. |

Import behavior:

1. Each valid row creates one `evaluation_tasks` record with `source_type = imported_excel`.
2. The original Chinese instruction is saved to `raw_instruction`.
3. Empty rows are skipped.
4. Rows whose instruction is too short are returned in `errors` and do not block other rows.
5. The API returns only `raw_instruction_preview`, not the full instruction, in the import result list.
6. Importing does not create `task_specs`, `evaluation_criteria`, `test_cases`, `conversations`, `evaluation_results`, or `reports`.
7. Users must open imported tasks one by one and call `POST /api/v1/evaluation-tasks/{task_id}/task-spec` to generate and confirm evaluation standards.
8. During manual standard generation, official Excel row `id=1` reuses the built-in delivery-contract template only when the instruction contains `飞毛腿`, `配送`, and a contract-effective phrase such as `合同生效`, `合同已生效`, or `合同已成功签署`; official row `id=2` reuses the built-in course-live template only when the instruction also contains `课程`, `低延迟直播`, and `直播`.
9. Other Excel rows still use the same AI TaskSpec Parser and EvaluationCriterion Generator path as `pasted_text`; the backend does not add id=3 / id=4 special templates.

Error codes:

| Code | Meaning |
|---|---|
| `UNSUPPORTED_EXCEL_FILE_TYPE` | The uploaded file is not a valid `.xlsx` file. |
| `EXCEL_REQUIRED_COLUMN_MISSING` | The sheet does not contain `任务指令示例`. |
| `NO_IMPORTABLE_EXCEL_TASKS` | The sheet has no valid importable instruction rows. |

## Table Fields

### evaluation_tasks

| Field | Description |
|---|---|
| `id` | UUID-semantic string primary key |
| `name` | Task display name |
| `source_type` | `builtin`, `pasted_text`, or `imported_excel` |
| `builtin_key` | Nullable built-in template key |
| `raw_instruction` | Saved source instruction |
| `status` | Sprint task state |
| `created_at`, `updated_at` | Timestamps |

### agent_configs

| Field | Description |
|---|---|
| `archived_at` | Nullable stop timestamp. When set, the Agent is hidden from default lists and blocked from new runs. |

### conversations

| Field | Description |
|---|---|
| `agent_config_id` | Nullable tested-Agent config id used for deletion protection and historical traceability. |

## P0.5-1 Real Model Agent

`POST /api/v1/evaluation-tasks/{task_id}/conversations:run` accepts:

```json
{
  "runs_per_case": 3,
  "agent_source": "mock"
}
```

Supported values:

- `mock`: default local rule-driven Agent.
- `real_model`: backend-configured OpenAI-compatible Chat Completions Agent.

Model status:

```text
GET /api/v1/model-config/status
```

The response only includes `configured`, `provider`, `base_url_configured`, and `model_name`. It never includes the API Key.

Connection test:

```text
POST /api/v1/model-config/test
```

If the backend model environment variables are missing, the API returns `MODEL_CONFIG_NOT_CONFIGURED`. Real-model call failures mark the affected Conversation as `failed` with `failure_reason`; the remaining batch continues.

## P0.5-2 AI TestCases And User Simulation

The product UI defaults to AI smart testing:

```json
{
  "test_case_source": "llm_generated"
}
```

```json
{
  "runs_per_case": 1,
  "agent_source": "real_model",
  "user_simulator_source": "llm_based"
}
```

The rule baseline mode uses `test_case_source = rule_based` and `user_simulator_source = rule_based`, while the tested Agent remains `real_model`.

P0.5-2 keeps the internal evaluation roles separate from the selected tested Agent:

1. `LLMTestCaseGenerator`: creates task-specific structured TestCases.
2. `LLMUserSimulator`: creates contextual user turns.
3. `SingleModelClient`: acts as the tested real-model Agent selected through `agent_config_id`.

AI TestCase output and AI user replies are JSON Schema validated. Invalid TestCase output retries once and then visibly falls back to the rule baseline generator. Invalid AI user simulation also falls back visibly and stores a `fallback_reason`. No model Key is stored or returned.

No database schema changes are required. TestCase display metadata is stored in `user_profile._generation_metadata` and exposed as readable API fields:

- `scenario_name`
- `test_goal`
- `behavior_strategy`
- `test_case_source`
- `user_simulator_source`
- `fallback_reason`

### task_specs

| Field | Description |
|---|---|
| `id` | UUID-semantic string primary key |
| `task_id` | Parent task foreign key |
| `version` | TaskSpec version |
| `role`, `goal` | Structured task metadata |
| `flow_nodes`, `knowledge_points`, `constraints`, `fatal_rules`, `ending_conditions` | SQLAlchemy JSON fields |
| `raw_spec` | Full structured JSON |
| `status` | `draft` or `confirmed` |
| `validation_errors` | Nullable validation details |
| `confirmed_at` | Nullable confirmation timestamp |
| `created_at`, `updated_at` | Timestamps |

### evaluation_criteria

| Field | Description |
|---|---|
| `id` | UUID-semantic string primary key |
| `task_id`, `task_spec_id` | Foreign keys |
| `criterion_key`, `name`, `category`, `description` | Criterion identity and meaning |
| `required`, `score_dimension`, `judge_method`, `pass_condition` | Fixed Sprint 1 evaluation metadata |
| `trigger_condition` | Nullable FAQ trigger |
| `weight`, `severity`, `evidence_required` | Fixed evaluation metadata |
| `created_at` | Timestamp |

### test_cases

| Field | Description |
|---|---|
| `id`, `task_id` | UUID-semantic primary key and parent task foreign key |
| `test_case_key`, `user_type` | Stable template key and coverage type |
| `target_criteria_ids` | SQLAlchemy JSON list of bound criterion IDs |
| `user_profile`, `hidden_information`, `behavior_script` | SQLAlchemy JSON simulator inputs |
| `trigger_strategy`, `expected_agent_behavior`, `stop_condition` | Rule-runner guidance |
| `expected_labels` | SQLAlchemy JSON expected branch metadata |
| `status`, `created_at`, `updated_at` | State and timestamps |

### conversations

| Field | Description |
|---|---|
| `id`, `task_id`, `test_case_id` | UUID-semantic primary key and foreign keys |
| `run_index` | Per-TestCase run number |
| `agent_source` | Explicitly `mock` in Sprint 2 |
| `status`, `failure_reason` | Conversation result and nullable captured error |
| `started_at`, `completed_at`, `created_at` | Timestamps |

### conversation_turns

| Field | Description |
|---|---|
| `id`, `conversation_id` | UUID-semantic primary key and parent foreign key |
| `turn_number`, `speaker`, `content` | Ordered multi-turn transcript |
| `created_at` | Timestamp |

### check_results

| Field | Description |
|---|---|
| `id`, `task_id`, `conversation_id`, `criterion_id` | UUID-semantic primary key and foreign keys |
| `passed`, `triggered`, `score_delta`, `severity`, `reason` | User-visible or internal check outcome |
| `evidence_turn_ids` | SQLAlchemy JSON list of referenced turn IDs |
| `judge_method`, `evaluator_output`, `visibility`, `diagnostic_code` | Evaluator metadata and evidence-missing handling |
| `created_at` | Timestamp |

### evidence_items

| Field | Description |
|---|---|
| `id`, `task_id`, `conversation_id`, `check_result_id`, `criterion_id` | UUID-semantic primary key and foreign keys |
| `turn_ids` | SQLAlchemy JSON list of referenced turn IDs |
| `quote_text`, `judgement`, `deduction_reason` | User-visible evidence and explanation |
| `created_at` | Timestamp |

### evaluation_results

| Field | Description |
|---|---|
| `id`, `task_id`, `conversation_id` | UUID-semantic primary key and foreign keys |
| `overall_score`, `dimension_scores`, `risk_level` | Conversation-level score summary |
| `task_completed`, `fatal_rule_hit`, `summary`, `confidence_flags` | Evaluation metadata |
| `created_at` | Timestamp |

### reports

| Field | Description |
|---|---|
| `id`, `task_id` | UUID-semantic primary key and parent task foreign key |
| `report_type` | P0 fixed value: `markdown` |
| `status` | `pending`, `generated`, or `failed` |
| `overall_score`, `dimension_scores`, `risk_level`, `fatal_summary` | Persisted report summary copied from `report_json` |
| `user_type_breakdown`, `report_json` | SQLAlchemy JSON structured report |
| `markdown_content` | Markdown generated by the backend from `report_json` |
| `failure_reason` | Nullable report generation failure details |
| `generated_at`, `created_at`, `updated_at` | Timestamps |

## Manual Verification

1. Run `python -m alembic upgrade head`.
2. Start the backend and open `http://127.0.0.1:8000/docs`.
3. Create either built-in task, generate its TaskSpec, and confirm it.
4. Call `POST /api/v1/evaluation-tasks/{task_id}/test-cases:generate` and verify 8 TestCases.
5. Call `POST /api/v1/evaluation-tasks/{task_id}/conversations:run` with `{}` and verify 24 completed mock Conversations.
6. Optionally configure model environment variables and call `POST /api/v1/evaluation-tasks/{task_id}/conversations:run` with `{"agent_source":"real_model"}`.
7. Load one Conversation and verify its ordered `turns`.
8. For debug verification only, run another confirmed task with `{"fail_test_case_key":"TC08"}` and verify only TC08 run 1 fails while the other Conversations complete.
9. Call `POST /api/v1/evaluation-tasks/{task_id}/evaluate` and verify EvaluationResult, CheckResult, and EvidenceItem records.
10. Call `POST /api/v1/evaluation-tasks/{task_id}/report` and verify a generated Markdown report.
11. Call `GET /api/v1/evaluation-tasks/{task_id}/report/markdown` and verify the saved Markdown content is returned.
