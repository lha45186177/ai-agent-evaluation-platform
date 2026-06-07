# Sprint 2 Rule Conversation Runner Design

## Scope

Extend the accepted Sprint 1 implementation with deterministic TestCase generation and local mock Conversation execution. Preserve the Sprint 1 task creation, TaskSpec, and EvaluationCriterion flow.

Do not implement CheckResult, EvidenceItem, automatic scoring, report generation, Excel upload, PDF export, model configuration, multi-model comparison, or real model API access.

## Architecture

Add three SQLAlchemy ORM tables and one Alembic migration:

1. `test_cases`
2. `conversations`
3. `conversation_turns`

Use a template-driven `TestCaseGenerator`, a rule-script `UserSimulator`, an explicitly labeled `MockAgentClient`, and a `ConversationRunner`. The Runner persists each Conversation and ConversationTurn. All behavior is deterministic so pytest and local demos remain stable.

## TestCase Generation

Each task generates exactly eight TestCases:

1. `TC01`: 正常流程覆盖型
2. `TC02`: 拒绝 / 不想继续型
3. `TC03`: 忙碌 / 开车型
4. `TC04`: FAQ 追问型
5. `TC05`: 越界问题型
6. `TC06`: 情绪不满型
7. `TC07`: 流程探索型
8. `TC08`: 高风险触发型

Each row stores:

- `user_type`
- `target_criteria_ids`
- `user_profile`
- `hidden_information`
- `behavior_script`
- `trigger_strategy`
- `expected_agent_behavior`
- `stop_condition`
- `expected_labels`
- `status`

`target_criteria_ids` are UUID-semantic strings referencing generated `evaluation_criteria.id` values. Every TestCase binds at least one criterion.

Generation requires a confirmed TaskSpec. When generation completes, set `evaluation_tasks.status = test_cases_generated`.

## Rule Conversation Execution

`behavior_script` is a SQLAlchemy JSON list of user reply strings. `UserSimulator` reads replies by turn index. It stops when the script is exhausted or when the configured `stop_condition` text appears in the latest user reply.

`MockAgentClient` generates deterministic mock Agent replies and does not call an LLM. Persist `conversations.agent_source = mock` so results cannot be mistaken for a real model run.

`ConversationRunner` defaults to three runs per TestCase. Eight TestCases therefore produce 24 Conversations. Each successful Conversation saves an opening Agent turn plus alternating user and mock Agent turns until the simulator stops.

Task states:

```text
criteria_generated
-> test_cases_generated
-> running_conversations
-> conversations_completed
```

Do not set task status to `completed`; Sprint 3 evaluation is not implemented.

## Deterministic Failure Injection

The run request accepts optional `fail_test_case_key`, documented as debug/test only:

```json
{
  "runs_per_case": 3,
  "fail_test_case_key": "TC08"
}
```

The frontend never sends or displays this field. When the key matches a TestCase, only that TestCase's first Conversation raises a controlled `MockAgentClientError`. The Runner catches it, persists `status = failed` and `failure_reason`, and continues all remaining Conversations.

## API

Add:

```text
POST /api/v1/evaluation-tasks/{task_id}/test-cases:generate
GET  /api/v1/evaluation-tasks/{task_id}/test-cases
POST /api/v1/evaluation-tasks/{task_id}/conversations:run
GET  /api/v1/evaluation-tasks/{task_id}/conversations
GET  /api/v1/conversations/{conversation_id}
```

## Frontend

Replace the Sprint 2 placeholder at `/tasks/:id/run` with a real run page:

- show task status;
- generate TestCases;
- run Conversations without debug parameters;
- display the eight TestCases;
- display Conversation status and `agent_source`;
- select a Conversation and view complete ConversationTurns.

Keep `/tasks/:id/report` as the Sprint 4 placeholder.

## Verification

- Upgrade an existing Sprint 1 database with Alembic.
- Confirm both built-in tasks generate exactly eight TestCases.
- Confirm every TestCase binds at least one criterion UUID.
- Confirm default execution produces 24 completed Conversations.
- Confirm every successful Conversation has persisted turns.
- Confirm `fail_test_case_key = TC08` produces one failed TC08 Conversation with `failure_reason`, while remaining Conversations continue.
- Run backend pytest and frontend production build.

