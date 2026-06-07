# P0 Report Credibility Fix Design

## Scope

This is a P0 credibility fix only. It does not enter P0.5, connect real model APIs, add model configuration, read API keys, change database schema, change score weights, change `report_json` structure, or rework the report pipeline.

## Root Causes

1. Markdown repeats key failed nodes and evidence because `_to_markdown()` iterates raw `report_json.key_failed_nodes` and `report_json.evidence_items`.
2. The out-of-scope refund response is correct but fails the generic question-response branch because that branch does not recognize "范围" or "客服" as a valid fallback.
3. FAQ triggering is too broad and FAQ failure evidence reuses generic question evidence, which can bind an unrelated earlier question or fall back to the opening Agent turn.

## Design

1. Add FAQ-specific trigger and evidence selection in `evaluation_services.py`.
   - Target FAQ criteria still take priority.
   - Non-target FAQ criteria trigger only when the user question contains criterion-specific topic words.
   - FAQ evidence returns only the triggering user question and its next Agent answer.
   - If no related FAQ Q&A pair exists, evidence stays empty so the existing `EvidenceExtractor` marks the deduction `internal_only + evidence_missing`.

2. Add out-of-scope fallback handling in `SemanticJudge`.
   - For the "越界问题使用兜底话术" criterion, recognize replies such as "账号退款不在本次通知范围内，建议联系对应客服处理。" as passing.
   - Keep other semantic and scoring behavior unchanged.

3. Aggregate Markdown-only output in `report_services.py`.
   - Keep `report_json` unchanged.
   - Group key failed nodes and evidence by `criterion_key`.
   - Show occurrence count, total deduction, representative reason, and representative evidence.
   - Add fatal risk explanation that severe risk has priority over score.

## Verification

- Sprint 3 tests cover FAQ trigger narrowing, FAQ evidence binding, missing FAQ evidence internalization, and out-of-scope fallback passing.
- Sprint 4 tests cover Markdown key-node aggregation, evidence aggregation, fatal explanation text, and unchanged `report_json` key set.
- Full verification runs backend pytest, frontend build, static demo cleanup check, and `git diff --check`.
