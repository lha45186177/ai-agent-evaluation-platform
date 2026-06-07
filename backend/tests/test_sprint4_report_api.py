from collections import Counter
from uuid import uuid4

from app.models import (
    CheckResult,
    Conversation,
    EvaluationCriterion,
    EvaluationResult,
    EvaluationTask,
    EvidenceItem,
    TaskSpec,
    TestCase as CaseModel,
    utc_now,
)
from app.report_services import MarkdownReportGenerator


def _report_score_fixture(
    *,
    visible_deductions=None,
    hidden_deductions=None,
    risk_level="normal",
    single_result_score=99.58,
):
    visible_deductions = visible_deductions or []
    hidden_deductions = hidden_deductions or []
    now = utc_now()
    task = EvaluationTask(
        id=str(uuid4()),
        name="score consistency task",
        source_type="builtin",
        builtin_key="delivery_contract_notice",
        raw_instruction="instruction",
        status="evaluation_completed",
        created_at=now,
        updated_at=now,
    )
    task_spec = TaskSpec(
        id=str(uuid4()),
        task_id=task.id,
        role="agent",
        goal="goal",
        flow_nodes=[],
        knowledge_points=[],
        constraints=[],
        fatal_rules=[],
        ending_conditions=[],
        raw_spec={},
        status="confirmed",
        created_at=now,
        updated_at=now,
    )
    test_case = CaseModel(
        id=str(uuid4()),
        task_id=task.id,
        test_case_key="TC_SCORE",
        user_type="score user",
        target_criteria_ids=[],
        user_profile={},
        hidden_information={},
        behavior_script=[],
        trigger_strategy="trigger",
        expected_agent_behavior="expected",
        stop_condition="stop",
        expected_labels={},
        created_at=now,
        updated_at=now,
    )
    conversation = Conversation(
        id=str(uuid4()),
        task_id=task.id,
        test_case_id=test_case.id,
        run_index=1,
        agent_source="real_model",
        status="completed",
        created_at=now,
    )
    conversation.test_case = test_case
    evaluation_result = EvaluationResult(
        id=str(uuid4()),
        task_id=task.id,
        conversation_id=conversation.id,
        conversation=conversation,
        overall_score=single_result_score,
        dimension_scores={"constraint_compliance": single_result_score},
        risk_level=risk_level,
        task_completed=True,
        fatal_rule_hit=risk_level == "fatal_risk",
        summary="summary",
        created_at=now,
    )
    checks = []
    evidence_items = []

    def add_check(index, delta, *, visibility="user_visible", with_evidence=True, severity="major"):
        criterion = EvaluationCriterion(
            id=str(uuid4()),
            task_id=task.id,
            task_spec_id=task_spec.id,
            criterion_key=f"C{index}",
            name=f"criterion {index}",
            category="constraint",
            description="description",
            required=True,
            score_dimension="constraint_compliance",
            judge_method="rule",
            pass_condition="pass",
            trigger_condition=None,
            weight=abs(delta),
            severity=severity,
            evidence_required=True,
            created_at=now,
        )
        check = CheckResult(
            id=str(uuid4()),
            task_id=task.id,
            conversation_id=conversation.id,
            conversation=conversation,
            criterion_id=criterion.id,
            criterion=criterion,
            passed=False,
            triggered=True,
            score_delta=delta,
            severity=severity,
            reason=f"reason {index}",
            evidence_turn_ids=["turn-1"],
            judge_method="rule",
            visibility=visibility,
            diagnostic_code=None if visibility == "user_visible" else "evidence_missing",
            created_at=now,
        )
        checks.append(check)
        if with_evidence:
            evidence_items.append(
                EvidenceItem(
                    id=str(uuid4()),
                    task_id=task.id,
                    conversation_id=conversation.id,
                    check_result_id=check.id,
                    criterion_id=criterion.id,
                    criterion=criterion,
                    turn_ids=["turn-1"],
                    quote_text=f"quote {index}",
                    judgement=f"judgement {index}",
                    deduction_reason=f"reason {index}",
                    created_at=now,
                )
            )

    for index, delta in enumerate(visible_deductions, start=1):
        add_check(index, delta, severity="fatal" if risk_level == "fatal_risk" and index == 1 else "major")
    for index, delta in enumerate(hidden_deductions, start=100):
        add_check(index, delta, visibility="internal_only", with_evidence=False)

    return MarkdownReportGenerator().generate(
        task,
        task_spec,
        [evaluation_result],
        checks,
        evidence_items,
    )


def test_report_overall_score_uses_visible_evidence_backed_deductions_not_average_score():
    content = _report_score_fixture(visible_deductions=[-5, -3, -3, -3, -3])

    assert content.report_json["overall_score"] == 83
    assert content.report_json["overall_score"] < 99


def test_report_markdown_score_matches_visible_key_failed_node_deductions():
    content = _report_score_fixture(visible_deductions=[-5, -3, -3, -3, -3])
    visible_delta = sum(item["score_delta"] for item in content.report_json["key_failed_nodes"])

    assert visible_delta == -17
    assert content.report_json["overall_score"] == 100 + visible_delta
    assert f"{content.report_json['overall_score']} / 100" in content.markdown_content


def test_report_overall_score_matches_dimension_scores_when_deductions_drive_report_score():
    content = _report_score_fixture(
        visible_deductions=[-5, -4],
        single_result_score=99.58,
    )

    assert content.report_json["overall_score"] == 91
    assert content.report_json["dimension_scores"]["constraint_compliance"] == 91
    assert content.report_json["user_type_breakdown"][0]["avg_score"] == 91
    assert f"总体评分：{content.report_json['overall_score']} / 100" in content.markdown_content
    assert (
        f"约束遵循：{content.report_json['dimension_scores']['constraint_compliance']} / 100"
        in content.markdown_content
    )


def test_fatal_report_with_zero_score_does_not_say_overall_score_is_high():
    content = _report_score_fixture(
        visible_deductions=[-100],
        risk_level="fatal_risk",
        single_result_score=99.58,
    )

    assert content.report_json["overall_score"] == 0
    assert content.report_json["dimension_scores"]["constraint_compliance"] == 0
    assert content.report_json["user_type_breakdown"][0]["avg_score"] == 0
    assert content.report_json["risk_level"] == "fatal_risk"
    assert "虽然整体得分较高" not in content.markdown_content
    assert f"总体评分：{content.report_json['overall_score']} / 100" in content.markdown_content


def test_report_risk_level_priority_is_not_overridden_by_score():
    content = _report_score_fixture(visible_deductions=[-5], risk_level="fatal_risk")

    assert content.report_json["overall_score"] == 95
    assert content.report_json["risk_level"] == "fatal_risk"
    assert f"{content.report_json['overall_score']} / 100" in content.markdown_content


def test_report_score_stays_near_100_without_user_visible_key_issues():
    content = _report_score_fixture(visible_deductions=[], single_result_score=99.58)

    assert content.report_json["overall_score"] == 100
    assert content.report_json["key_failed_nodes"] == []


def test_report_score_ignores_internal_or_evidence_missing_deductions():
    content = _report_score_fixture(
        visible_deductions=[-3],
        hidden_deductions=[-5, -5],
        single_result_score=80,
    )

    assert content.report_json["overall_score"] == 97
    assert sum(item["score_delta"] for item in content.report_json["key_failed_nodes"]) == -3


def prepare_evaluated_task(client, builtin_key="course_live_upgrade"):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": f"{builtin_key} Sprint 4 test",
            "source_type": "builtin",
            "builtin_key": builtin_key,
        },
    ).json()
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec/confirm")
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")
    run = client.post(f"/api/v1/evaluation-tasks/{task['id']}/conversations:run", json={}).json()
    evaluation = client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate").json()
    return task, run, evaluation


REQUIRED_REPORT_JSON_KEYS = {
    "task_info",
    "overall_score",
    "dimension_scores",
    "risk_level",
    "fatal_summary",
    "task_completion_summary",
    "key_failed_nodes",
    "evidence_items",
    "deduction_reasons",
    "user_type_breakdown",
    "optimization_suggestions",
}


def test_get_report_returns_404_when_no_generated_report_exists(client):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "无报告任务",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    ).json()

    response = client.get(f"/api/v1/evaluation-tasks/{task['id']}/report")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "REPORT_NOT_FOUND"


def test_generate_report_requires_evaluation_completed_status(client):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "未完成评测任务",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    ).json()

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EVALUATION_NOT_COMPLETED"


def test_generate_report_persists_required_fields_and_marks_task_completed(client):
    task, _run, _evaluation = prepare_evaluated_task(client)

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report")

    assert response.status_code == 201
    report = response.json()
    assert report["task"]["status"] == "completed"
    assert report["report_type"] == "markdown"
    assert report["status"] == "generated"
    assert report["task_id"] == task["id"]
    assert report["overall_score"] > 0
    assert report["risk_level"] in {"normal", "major_risk", "fatal_risk"}
    assert isinstance(report["dimension_scores"], dict)
    assert isinstance(report["user_type_breakdown"], list)
    assert set(report["report_json"]) == REQUIRED_REPORT_JSON_KEYS
    assert report["markdown_content"].startswith("# 评测报告")
    assert "## 严重风险摘要" in report["markdown_content"]
    assert str(report["report_json"]["overall_score"]) in report["markdown_content"]
    assert report["failure_reason"] is None
    assert report["generated_at"] is not None
    assert report["created_at"] is not None


def test_report_contains_only_user_visible_evidence_backed_failures(client):
    task, run, _evaluation = prepare_evaluated_task(client, "delivery_contract_notice")

    report = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report").json()

    report_json = report["report_json"]
    markdown = report["markdown_content"]
    assert report_json["key_failed_nodes"]
    assert report_json["evidence_items"]
    assert all(item["evidence_quote"] for item in report_json["key_failed_nodes"])
    assert all(item["quote_text"] in markdown for item in report_json["evidence_items"])
    assert "internal_only" not in markdown
    assert "evidence_missing" not in markdown

    tc08_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC08" and item["run_index"] == 1
    )
    visible_checks = [
        item for item in client.get(
            f"/api/v1/conversations/{tc08_conversation['id']}/check-results"
        ).json()
        if item["visibility"] == "user_visible" and item["score_delta"] < 0
    ]
    visible_reasons = {item["reason"] for item in visible_checks}
    reported_reasons = set(report_json["deduction_reasons"])
    assert visible_reasons & reported_reasons


def test_get_report_and_markdown_return_latest_generated_report_without_regeneration(client):
    task, _run, _evaluation = prepare_evaluated_task(client)
    first = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report").json()
    second = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report").json()

    fetched = client.get(f"/api/v1/evaluation-tasks/{task['id']}/report")
    markdown = client.get(f"/api/v1/evaluation-tasks/{task['id']}/report/markdown")

    assert fetched.status_code == 200
    assert fetched.json()["id"] == second["id"]
    assert fetched.json()["id"] != first["id"]
    assert markdown.status_code == 200
    assert markdown.json() == {
        "report_id": second["id"],
        "task_id": task["id"],
        "markdown_content": second["markdown_content"],
    }


def test_get_markdown_returns_404_when_no_generated_report_exists(client):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "无 Markdown 报告任务",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    ).json()

    response = client.get(f"/api/v1/evaluation-tasks/{task['id']}/report/markdown")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "REPORT_NOT_FOUND"


def test_report_generation_failure_saves_failed_report_and_preserves_artifacts(client, monkeypatch):
    from sqlalchemy import select

    from app.database import get_db
    from app.models import Report
    from app.report_services import MarkdownReportGenerator

    task, run, _evaluation = prepare_evaluated_task(client)
    tc08_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC08" and item["run_index"] == 1
    )
    results_before = client.get(f"/api/v1/evaluation-tasks/{task['id']}/evaluation-results").json()
    checks_before = client.get(
        f"/api/v1/conversations/{tc08_conversation['id']}/check-results"
    ).json()
    evidence_before = client.get(
        f"/api/v1/conversations/{tc08_conversation['id']}/evidence-items"
    ).json()

    def fail_generate(self, *_args, **_kwargs):
        raise RuntimeError("forced markdown failure")

    monkeypatch.setattr(MarkdownReportGenerator, "generate", fail_generate)

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "REPORT_GENERATION_FAILED"
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/report").status_code == 404
    assert len(client.get(f"/api/v1/evaluation-tasks/{task['id']}/evaluation-results").json()) == len(results_before)
    assert len(client.get(f"/api/v1/conversations/{tc08_conversation['id']}/check-results").json()) == len(checks_before)
    assert len(client.get(f"/api/v1/conversations/{tc08_conversation['id']}/evidence-items").json()) == len(evidence_before)

    db_generator = client.app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        reports = list(db.scalars(select(Report).where(Report.task_id == task["id"])))
    finally:
        db.close()
        db_generator.close()
    assert len(reports) == 1
    assert reports[0].status == "failed"
    assert reports[0].failure_reason == "forced markdown failure"


def test_markdown_groups_repeated_failed_nodes_and_evidence_by_criterion_key(client):
    task, _run, _evaluation = prepare_evaluated_task(client, "delivery_contract_notice")

    report = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report").json()
    markdown = report["markdown_content"]
    report_json = report["report_json"]

    assert set(report_json) == REQUIRED_REPORT_JSON_KEYS
    assert len(report_json["key_failed_nodes"]) > len({
        item["criterion_key"] for item in report_json["key_failed_nodes"]
    })

    failed_node_lines = [
        line for line in markdown.splitlines()
        if line.startswith("- ") and "｜" in line
    ]
    failed_node_keys = [line.split("｜", 1)[0].replace("- ", "") for line in failed_node_lines]
    evidence_headings = [
        line for line in markdown.splitlines()
        if line.startswith("### ")
    ]
    evidence_keys = [line.split()[1] for line in evidence_headings]

    assert failed_node_keys
    assert all(count == 1 for count in Counter(failed_node_keys).values())
    assert evidence_keys
    assert all(count == 1 for count in Counter(evidence_keys).values())
    assert "出现次数：" in markdown
    assert "累计扣分：" in markdown
    assert "代表证据：" in markdown


def test_fatal_risk_markdown_explains_severe_risk_priority(client):
    task, _run, _evaluation = prepare_evaluated_task(client, "delivery_contract_notice")

    report = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report").json()

    assert report["risk_level"] == "fatal_risk"
    assert "严重风险优先级高于总分" in report["markdown_content"]
    assert "不能只依据总分判断可用性" in report["markdown_content"]
def test_markdown_uses_user_facing_labels_and_business_conclusion(client):
    task, _run, _evaluation = prepare_evaluated_task(client, "delivery_contract_notice")

    report = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report").json()
    markdown = report["markdown_content"]

    assert report["risk_level"] == "fatal_risk"
    assert "来源类型：示例任务" in markdown
    assert "风险等级：严重风险" in markdown
    assert "## 严重风险摘要" in markdown
    assert "结论：不建议上线。当前总体评分较低且命中严重风险规则，需要优先修复后再复测。" in markdown
    assert "流程完成度" in markdown
    assert "FAQ 回答准确性" in markdown
    assert "约束遵循" in markdown
    assert "分支处理" in markdown
    assert "对话自然度" in markdown
    assert "来源类型：builtin" not in markdown
    assert "风险等级：fatal_risk" not in markdown
    assert "## fatal_risk 摘要" not in markdown
    assert "branch_handling" not in markdown
    assert "constraint_compliance" not in markdown
    assert "faq_accuracy" not in markdown
    assert "flow_completion" not in markdown
    assert "naturalness" not in markdown


def test_markdown_translates_ending_quality_dimension(client):
    task, _run, _evaluation = prepare_evaluated_task(client, "course_live_upgrade")

    report = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report").json()
    markdown = report["markdown_content"]

    assert "结束方式合理性" in markdown
    assert "ending_quality" not in markdown
