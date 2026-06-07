# P0 Demo Conversation And Report Dedup Design

## Scope

This is a P0 Demo display fix only. It does not enter P0.5 and does not add real model APIs, model configuration, API key reads, database changes, scoring changes, report generation changes, or report JSON changes.

## Mock Conversation Continuity

`ConversationRunner` keeps its existing loop, stop conditions, and persistence behavior. Its only change is passing the current `user_turn_index` to `MockAgentClient.reply()`.

`MockAgentClient` remains a deterministic local mock. It chooses wording by builtin task, TestCase key, and current user turn index. For normal delivery conversations, replies progress from availability confirmation to order-volume reminder and closing wording. Refusal, driving, FAQ, and high-risk cases also avoid repeating the same sentence across turns.

## Report Key Issue Aggregation

`TaskReport.tsx` aggregates `reportJson.key_failed_nodes` with `useMemo`. The grouping key is `criterion_name`. Each grouped item shows:

- Rule name.
- Occurrence count.
- Total deduction.
- First representative deduction reason.
- First representative evidence quote.

The change is presentation-only. Backend `report_json`, report generation services, stored Markdown, displayed Markdown, and Markdown download behavior remain unchanged.

## Verification

- Extend `源码/scripts/demo-cleanup-check.mjs` with static assertions for aggregation and the MockAgent round parameter.
- Extend Sprint 2 backend tests to require deterministic round-aware replies and confirm persisted normal-flow Agent turns are not repeated.
- Run static check, frontend build, full backend pytest, and `git diff --check`.
