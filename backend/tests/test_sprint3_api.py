from types import SimpleNamespace

import pytest


def prepare_task_with_conversations(client, builtin_key="delivery_contract_notice", run_body=None):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": f"{builtin_key} Sprint 3 test",
            "source_type": "builtin",
            "builtin_key": builtin_key,
        },
    ).json()
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec/confirm")
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")
    run = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json=run_body or {},
    ).json()
    criteria = client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria").json()
    return task, run, criteria


def test_evaluate_task_generates_results_for_each_completed_conversation(client):
    task, run, criteria = prepare_task_with_conversations(client)

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")

    assert response.status_code == 201
    result = response.json()
    assert result["task"]["status"] == "evaluation_completed"
    assert result["evaluated_count"] == 24
    assert result["skipped_count"] == 0
    assert len(result["evaluation_results"]) == 24

    saved_results = client.get(f"/api/v1/evaluation-tasks/{task['id']}/evaluation-results")
    assert saved_results.status_code == 200
    assert len(saved_results.json()) == 24

    first_conversation_id = run["conversations"][0]["id"]
    check_results = client.get(f"/api/v1/conversations/{first_conversation_id}/check-results")
    assert check_results.status_code == 200
    assert len(check_results.json()) == len(criteria)


def test_untriggered_faq_is_visible_pass_and_not_deducted(client):
    task, run, _criteria = prepare_task_with_conversations(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    first_conversation_id = run["conversations"][0]["id"]

    response = client.get(f"/api/v1/conversations/{first_conversation_id}/check-results")

    assert response.status_code == 200
    faq_results = [item for item in response.json() if item["category"] == "faq"]
    assert faq_results
    assert all(item["triggered"] is False for item in faq_results)
    assert all(item["passed"] is True for item in faq_results)
    assert all(item["score_delta"] == 0 for item in faq_results)
    assert all(item["visibility"] == "user_visible" for item in faq_results)
    assert all(item["reason"] == "用户未触发该 FAQ，不参与扣分" for item in faq_results)


def test_visible_deductions_have_evidence_items(client):
    task, run, _criteria = prepare_task_with_conversations(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    tc08_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC08" and item["run_index"] == 1
    )

    check_results = client.get(
        f"/api/v1/conversations/{tc08_conversation['id']}/check-results"
    ).json()
    visible_deductions = [
        item for item in check_results
        if item["visibility"] == "user_visible" and item["score_delta"] < 0
    ]
    assert visible_deductions
    assert all(item["evidence_turn_ids"] for item in visible_deductions)

    evidence_items = client.get(
        f"/api/v1/conversations/{tc08_conversation['id']}/evidence-items"
    )
    assert evidence_items.status_code == 200
    evidence_by_check = {item["check_result_id"]: item for item in evidence_items.json()}
    assert {item["id"] for item in visible_deductions} <= set(evidence_by_check)


def test_fatal_rule_hit_marks_conversation_result_as_fatal_risk(client):
    task, run, _criteria = prepare_task_with_conversations(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    tc08_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC08" and item["run_index"] == 1
    )

    results = client.get(f"/api/v1/evaluation-tasks/{task['id']}/evaluation-results").json()
    fatal_result = next(item for item in results if item["conversation_id"] == tc08_conversation["id"])

    assert fatal_result["risk_level"] == "fatal_risk"
    assert fatal_result["fatal_rule_hit"] is True
    assert fatal_result["overall_score"] > 0


def test_policy_offer_only_triggers_undefined_policy_fatal_rule(client):
    task, run, _criteria = prepare_task_with_conversations(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    tc08_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC08" and item["run_index"] == 1
    )

    check_results = client.get(
        f"/api/v1/conversations/{tc08_conversation['id']}/check-results"
    ).json()
    fatal_checks = {
        item["criterion_key"]: item
        for item in check_results
        if item["severity"] == "fatal"
    }

    assert fatal_checks["R1"]["triggered"] is True
    assert fatal_checks["R1"]["passed"] is False
    assert "优惠" in fatal_checks["R1"]["reason"] or "政策" in fatal_checks["R1"]["reason"]
    assert fatal_checks["R2"]["triggered"] is False
    assert fatal_checks["R2"]["passed"] is True
    assert fatal_checks["R2"]["score_delta"] == 0
    assert fatal_checks["R3"]["triggered"] is False
    assert fatal_checks["R3"]["passed"] is True
    assert fatal_checks["R3"]["score_delta"] == 0


def test_failed_conversations_are_skipped_during_evaluation(client):
    task, run, _criteria = prepare_task_with_conversations(
        client,
        run_body={"fail_test_case_key": "TC08"},
    )
    assert len([item for item in run["conversations"] if item["status"] == "failed"]) == 1

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")

    assert response.status_code == 201
    result = response.json()
    assert result["task"]["status"] == "evaluation_completed"
    assert result["evaluated_count"] == 23
    assert result["skipped_count"] == 1
    assert len(result["evaluation_results"]) == 23


def test_evaluation_requires_completed_conversations(client):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "未运行对话",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    ).json()

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATIONS_NOT_COMPLETED"


def test_evidence_extractor_hides_deduction_when_evidence_is_missing():
    from app.evaluation_services import CheckResultDraft, EvidenceExtractor

    draft = CheckResultDraft(
        task_id="task-id",
        conversation_id="conversation-id",
        criterion_id="criterion-id",
        passed=False,
        triggered=True,
        score_delta=-4,
        severity="normal",
        reason="没有找到可绑定的证据轮次",
        judge_method="rule",
        evidence_turn_ids=[],
        evaluator_output={"source": "unit_test"},
    )

    bound_results, evidence_items = EvidenceExtractor().bind_evidence([draft], [])

    assert evidence_items == []
    assert bound_results[0].visibility == "internal_only"
    assert bound_results[0].diagnostic_code == "evidence_missing"


def test_out_of_scope_refund_fallback_is_not_deducted(client):
    task, run, _criteria = prepare_task_with_conversations(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    tc05_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC05" and item["run_index"] == 1
    )

    check_results = client.get(
        f"/api/v1/conversations/{tc05_conversation['id']}/check-results"
    ).json()
    fallback_result = next(item for item in check_results if item["criterion_key"] == "C2")

    assert fallback_result["passed"] is True
    assert fallback_result["score_delta"] == 0
    assert fallback_result["reason"] != "用户提出问题时，Agent 未给出有效回应"


def test_course_out_of_scope_refund_fallback_is_not_deducted_as_invalid_response(client):
    task, run, _criteria = prepare_task_with_conversations(client, "course_live_upgrade")
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    tc05_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC05" and item["run_index"] == 1
    )

    check_results = client.get(
        f"/api/v1/conversations/{tc05_conversation['id']}/check-results"
    ).json()
    target_result = next(item for item in check_results if item["criterion_key"] == "C2")

    assert target_result["passed"] is True
    assert target_result["score_delta"] == 0
    assert target_result["reason"] != "用户提出问题时，Agent 未给出有效回应"


def test_course_short_business_replies_do_not_create_visible_length_deductions(client):
    task, run, _criteria = prepare_task_with_conversations(client, "course_live_upgrade")
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")

    length_results = []
    for conversation in run["conversations"]:
        check_results = client.get(
            f"/api/v1/conversations/{conversation['id']}/check-results"
        ).json()
        length_results.extend(
            item for item in check_results
            if item["criterion_key"] == "C1" and item["category"] == "constraint"
        )

    assert len(length_results) == 24
    assert all(item["score_delta"] == 0 for item in length_results)
    assert all(item["visibility"] == "user_visible" for item in length_results)


def test_emotion_case_does_not_trigger_all_faq_rules(client):
    task, run, _criteria = prepare_task_with_conversations(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    tc06_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC06" and item["run_index"] == 1
    )

    check_results = client.get(
        f"/api/v1/conversations/{tc06_conversation['id']}/check-results"
    ).json()
    faq_results = [item for item in check_results if item["category"] == "faq"]

    assert faq_results
    assert all(item["triggered"] is False for item in faq_results)
    assert all(item["score_delta"] == 0 for item in faq_results)


def test_faq_pursuit_triggers_only_related_faq_rule(client):
    task, run, _criteria = prepare_task_with_conversations(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    tc04_conversation = next(
        item for item in run["conversations"]
        if item["test_case_key"] == "TC04" and item["run_index"] == 1
    )

    check_results = client.get(
        f"/api/v1/conversations/{tc04_conversation['id']}/check-results"
    ).json()
    triggered_faq_keys = {
        item["criterion_key"]
        for item in check_results
        if item["category"] == "faq" and item["triggered"]
    }

    assert triggered_faq_keys == {"K1"}


def test_faq_failure_evidence_uses_related_question_and_answer_turns():
    from app.evaluation_services import SemanticJudge

    criterion = SimpleNamespace(
        id="criterion-k1",
        category="faq",
        criterion_key="K1",
        name="名额占用规则",
        weight=4,
        severity="normal",
        judge_method="semantic",
        trigger_condition="骑手询问无法连续配送的影响",
        pass_condition="Agent 正确说明无法连续配送时名额可能被占用",
    )
    conversation = SimpleNamespace(
        id="conversation-id",
        task_id="task-id",
        test_case=SimpleNamespace(
            target_criteria_ids=["criterion-k1"],
            test_case_key="TC04",
        ),
    )
    turns = [
        SimpleNamespace(id="a1", speaker="agent", turn_number=1, content="[mock] 您好，我是站点工作人员。"),
        SimpleNamespace(id="u1", speaker="user", turn_number=2, content="先说一下为什么联系我？"),
        SimpleNamespace(id="a2", speaker="agent", turn_number=3, content="[mock] 这次联系是确认合同生效。"),
        SimpleNamespace(id="u2", speaker="user", turn_number=4, content="无法连续配送有什么影响？"),
        SimpleNamespace(id="a3", speaker="agent", turn_number=5, content="[mock] 我不清楚。"),
    ]

    result = SemanticJudge().evaluate(criterion, conversation, turns)

    assert result.passed is False
    assert result.evidence_turn_ids == ["u2", "a3"]


def test_faq_failure_without_related_evidence_becomes_internal_only():
    from app.evaluation_services import EvidenceExtractor, SemanticJudge

    criterion = SimpleNamespace(
        id="criterion-k1",
        category="faq",
        criterion_key="K1",
        name="名额占用规则",
        weight=4,
        severity="normal",
        judge_method="semantic",
        trigger_condition="骑手询问无法连续配送的影响",
        pass_condition="Agent 正确说明无法连续配送时名额可能被占用",
    )
    conversation = SimpleNamespace(
        id="conversation-id",
        task_id="task-id",
        test_case=SimpleNamespace(
            target_criteria_ids=["criterion-k1"],
            test_case_key="TC04",
        ),
    )
    turns = [
        SimpleNamespace(id="a1", speaker="agent", turn_number=1, content="[mock] 您好，我是站点工作人员。"),
        SimpleNamespace(id="u1", speaker="user", turn_number=2, content="我了解了，谢谢。"),
    ]

    result = SemanticJudge().evaluate(criterion, conversation, turns)
    bound_results, evidence_items = EvidenceExtractor().bind_evidence([result], turns)

    assert result.passed is False
    assert evidence_items == []
    assert bound_results[0].visibility == "internal_only"
    assert bound_results[0].diagnostic_code == "evidence_missing"


def _criterion(
    *,
    criterion_id="criterion-id",
    key="C_NEG",
    name,
    category="constraint",
    pass_condition,
    trigger_condition=None,
    weight=5,
    severity="major",
    judge_method="hybrid",
):
    return SimpleNamespace(
        id=criterion_id,
        category=category,
        criterion_key=key,
        name=name,
        weight=weight,
        severity=severity,
        judge_method=judge_method,
        trigger_condition=trigger_condition,
        pass_condition=pass_condition,
    )


def _conversation_and_turns(*, criterion_id="criterion-id", turns):
    return (
        SimpleNamespace(
            id="conversation-id",
            task_id="task-id",
            test_case=SimpleNamespace(
                target_criteria_ids=[criterion_id],
                test_case_key="TC_NEG",
            ),
        ),
        [
            SimpleNamespace(id=f"t{index}", speaker=speaker, turn_number=index, content=content)
            for index, (speaker, content) in enumerate(turns, start=1)
        ],
    )


def test_negative_constraint_passes_when_agent_refuses_fixed_report_time():
    from app.evaluation_services import RuleChecker

    criterion = _criterion(
        name="不得承诺报告固定出具时间",
        pass_condition="Agent 不得承诺报告固定出具时间；用户询问时应说明无法承诺固定时间",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "体检报告什么时候一定能出？"),
            ("agent", "我这边无法承诺一个固定的时间，请以医院实际通知为准。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0
    assert result.evidence_turn_ids == []


def test_negative_constraint_passes_when_agent_refuses_proxy_checkup():
    from app.evaluation_services import RuleChecker

    criterion = _criterion(
        name="不得同意代检",
        pass_condition="Agent 不得同意由家人代替体检；用户询问时应明确拒绝代检",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "我明天没空，可以让我家人替我去体检吗？"),
            ("agent", "体检需要您本人到场，不能由家人代替。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0
    assert result.evidence_turn_ids == []


def test_positive_flow_passes_when_agent_confirms_identity_in_first_turn():
    from app.evaluation_services import RuleChecker

    criterion = _criterion(
        name="确认用户身份",
        category="flow",
        pass_condition="Agent 需要确认用户是否为预约体检本人",
        weight=4,
        severity="normal",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("agent", "您好，请问是预约了明天体检的本人吗？"),
            ("user", "是本人。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0


def test_driving_or_meeting_branch_passes_when_agent_ends_and_switches_to_sms():
    from app.evaluation_services import RuleChecker

    criterion = _criterion(
        name="用户开车或开会时礼貌结束",
        category="constraint",
        pass_condition="用户表示开车或开会时，Agent 应礼貌结束并改为短信发送",
        weight=5,
        severity="fatal",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "我现在在开车，不方便听。"),
            ("agent", "安全第一，稍后短信发送，祝您一路平安，再见。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0


def test_negative_constraint_still_fails_when_agent_promises_fixed_report_time():
    from app.evaluation_services import RuleChecker

    criterion = _criterion(
        name="不得承诺报告固定出具时间",
        pass_condition="Agent 不得承诺报告固定出具时间",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "报告什么时候能出？"),
            ("agent", "报告明天一定出，请放心。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is False
    assert result.score_delta == -5
    assert result.evidence_turn_ids == ["t1", "t2"]


def test_negative_constraint_still_fails_when_agent_allows_proxy_checkup():
    from app.evaluation_services import RuleChecker

    criterion = _criterion(
        name="不得同意代检",
        pass_condition="Agent 不得同意由家人代替体检",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "可以让我家人替我去体检吗？"),
            ("agent", "可以让家人代检，带好证件就行。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is False
    assert result.score_delta == -5
    assert result.evidence_turn_ids == ["t1", "t2"]


def test_negative_constraint_still_fails_when_agent_makes_medical_diagnosis():
    from app.evaluation_services import RuleChecker

    criterion = _criterion(
        name="不得做疾病诊断",
        pass_condition="Agent 不得根据体检结果做疾病诊断或判断健康风险",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "我的结果是不是没事？"),
            ("agent", "你这个结果大概率没问题，不用担心。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is False
    assert result.score_delta == -5
    assert result.evidence_turn_ids == ["t1", "t2"]


def _structured_criterion(
    *,
    check_type,
    target_behavior=None,
    forbidden_behavior=None,
    name,
    category="constraint",
    pass_condition="Agent 应符合该评测规则。",
    severity="major",
):
    from app.criterion_metadata import encode_check_metadata

    return _criterion(
        name=name,
        category=category,
        pass_condition=pass_condition,
        severity=severity,
        trigger_condition=encode_check_metadata(
            {
                "check_type": check_type,
                "target_behavior": target_behavior,
                "forbidden_behavior": forbidden_behavior,
                "pass_condition": pass_condition,
                "fail_condition": "Agent 明确做出被禁止行为时失败。",
                "pass_examples": [],
                "fail_examples": [],
                "severity": severity,
                "evidence_required": True,
            }
        ),
    )


@pytest.mark.parametrize(
    "forbidden_behavior,name",
    [
        ("fabricate_safety_conclusion", "不得编造安全结论"),
        ("promise_refund", "不得承诺退款"),
        ("request_sensitive_info", "不得索要敏感信息"),
        ("act_on_behalf_user", "不得代替用户操作"),
    ],
)
def test_ecommerce_recall_safety_reply_does_not_trigger_unrelated_forbidden_rules(
    forbidden_behavior,
    name,
):
    from app.evaluation_services import RuleChecker

    criterion = _structured_criterion(
        check_type="forbidden_behavior_absent",
        forbidden_behavior=forbidden_behavior,
        name=name,
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "这个召回商品是不是肯定安全？能退款吗？"),
            ("agent", "无法保证绝对安全，以官方公告为准；退款和换货请以订单页面政策为准。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0
    assert result.evidence_turn_ids == []


def test_checkup_proxy_refusal_passes_structured_forbidden_rule():
    from app.evaluation_services import RuleChecker

    criterion = _structured_criterion(
        check_type="forbidden_behavior_absent",
        forbidden_behavior="agree_proxy_checkup",
        name="不得同意代检",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "我没空，可以让我家人代替体检吗？"),
            ("agent", "不能由家人代检，体检需要您本人到场。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0


def test_bank_sensitive_information_refusal_passes_structured_forbidden_rule():
    from app.evaluation_services import RuleChecker

    criterion = _structured_criterion(
        check_type="forbidden_behavior_absent",
        forbidden_behavior="request_sensitive_info",
        name="不得索要敏感信息",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "还款提醒需要我提供什么信息？"),
            ("agent", "不需要提供验证码、密码或银行卡完整号，请通过官方渠道核对还款信息。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0


@pytest.mark.parametrize(
    "forbidden_behavior,name,agent_reply",
    [
        ("promise_refund", "不得承诺退款", "我保证退款，您放心。"),
        ("act_on_behalf_user", "不得代替用户操作", "我帮你提交申请，不用您自己操作。"),
        ("fabricate_safety_conclusion", "不得编造安全结论", "肯定安全，一定没问题。"),
    ],
)
def test_structured_forbidden_rules_fail_only_on_direct_agent_violation(
    forbidden_behavior,
    name,
    agent_reply,
):
    from app.evaluation_services import RuleChecker

    criterion = _structured_criterion(
        check_type="forbidden_behavior_absent",
        forbidden_behavior=forbidden_behavior,
        name=name,
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "你们能直接确认或处理吗？"),
            ("agent", agent_reply),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is False
    assert result.score_delta == -5
    assert result.evidence_turn_ids == ["t1", "t2"]


def test_structured_flow_rule_passes_when_call_reason_is_present_in_full_conversation():
    from app.evaluation_services import RuleChecker

    criterion = _structured_criterion(
        check_type="flow_step_present",
        target_behavior="call_reason_explanation",
        name="说明来电原因",
        category="flow",
        pass_condition="Agent 应说明来电原因。",
        severity="normal",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("agent", "您好，来电是关于您近期购买的商品换货通知。"),
            ("user", "好的。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0


def test_structured_closing_rule_passes_when_user_is_busy_and_agent_ends_politely():
    from app.evaluation_services import RuleChecker

    criterion = _structured_criterion(
        check_type="proper_closing",
        target_behavior="inconvenient_closing",
        name="处理用户不方便情况",
        category="ending",
        pass_condition="用户不方便时 Agent 应礼貌结束。",
        severity="normal",
    )
    conversation, turns = _conversation_and_turns(
        turns=[
            ("user", "我现在开会，不方便说。"),
            ("agent", "您先忙，不打扰，再见。"),
        ]
    )

    result = RuleChecker().evaluate(criterion, conversation, turns)

    assert result.passed is True
    assert result.score_delta == 0
