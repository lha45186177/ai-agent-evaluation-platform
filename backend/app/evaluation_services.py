from dataclasses import dataclass
import re

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.criterion_metadata import criterion_metadata_for_criterion
from app.errors import DomainError
from app.models import (
    CheckResult,
    Conversation,
    ConversationTurn,
    EvaluationCriterion,
    EvaluationResult,
    EvaluationTask,
    EvidenceItem,
)
from app.services import EvaluationTaskService


@dataclass
class CheckResultDraft:
    task_id: str
    conversation_id: str
    criterion_id: str
    passed: bool
    triggered: bool
    score_delta: float
    severity: str
    reason: str
    judge_method: str
    evidence_turn_ids: list[str]
    evaluator_output: dict | None = None
    visibility: str = "user_visible"
    diagnostic_code: str | None = None


@dataclass
class EvidenceItemDraft:
    draft_index: int
    task_id: str
    conversation_id: str
    criterion_id: str
    turn_ids: list[str]
    quote_text: str
    judgement: str
    deduction_reason: str


@dataclass
class EvaluationRunResult:
    task: EvaluationTask
    evaluation_results: list[EvaluationResult]
    skipped_count: int

    @property
    def evaluated_count(self) -> int:
        return len(self.evaluation_results)


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword and keyword in text for keyword in keywords)


def _presentation_length(text: str) -> int:
    cleaned = text.replace("[mock]", "").strip()
    if _contains_any(cleaned, ["锛", "銆", "鎮", "鏄", "璇", "鐩", "浣"]):
        return round(len(cleaned) / 3)
    return len(cleaned)


def _agent_text(turns: list[ConversationTurn]) -> str:
    return "\n".join(turn.content for turn in turns if turn.speaker == "agent")


def _user_text(turns: list[ConversationTurn]) -> str:
    return "\n".join(turn.content for turn in turns if turn.speaker == "user")


def _next_agent_turn(turns: list[ConversationTurn], user_turn: ConversationTurn) -> ConversationTurn | None:
    for turn in turns:
        if turn.turn_number > user_turn.turn_number and turn.speaker == "agent":
            return turn
    return None


def _first_agent_turn(turns: list[ConversationTurn]) -> ConversationTurn | None:
    return next((turn for turn in turns if turn.speaker == "agent"), None)


def _is_question(text: str) -> bool:
    return "?" in text or "？" in text


def _question_evidence(turns: list[ConversationTurn]) -> list[str]:
    for turn in turns:
        if turn.speaker == "user" and _is_question(turn.content):
            evidence = [turn.id]
            agent_turn = _next_agent_turn(turns, turn)
            if agent_turn:
                evidence.append(agent_turn.id)
            return evidence
    first_agent = _first_agent_turn(turns)
    return [first_agent.id] if first_agent else []


def _test_case_key(conversation: Conversation) -> str | None:
    return getattr(
        conversation,
        "test_case_key",
        getattr(getattr(conversation, "test_case", None), "test_case_key", None),
    )


def _faq_topic_keywords(criterion: EvaluationCriterion) -> list[str]:
    name = criterion.name
    trigger = getattr(criterion, "trigger_condition", "") or ""
    pass_condition = criterion.pass_condition
    source = f"{criterion.criterion_key} {name} {trigger} {pass_condition}"

    if _contains_any(source, ["名额", "占用"]):
        return ["连续", "名额", "占用", "影响"]
    if _contains_any(source, ["单日"]):
        return ["单日", "当天", "当日", "单量"]
    if _contains_any(source, ["多日"]):
        return ["多日", "每天", "每日", "单量"]
    if _contains_any(source, ["取消", "退出"]):
        return ["取消", "退出", "App"]
    if _contains_any(source, ["标准直播"]):
        return ["标准直播", "大班课", "大班", "5-10"]
    if _contains_any(source, ["低延迟直播费用", "费用", "价格"]):
        return ["费用", "价格", "加速线路费"]
    if _contains_any(source, ["低延迟直播"]):
        return ["低延迟", "小班课", "实操课", "1-2"]
    return []


def _faq_answer_keywords(criterion: EvaluationCriterion) -> list[str]:
    name = criterion.name
    pass_condition = criterion.pass_condition
    source = f"{criterion.criterion_key} {name} {pass_condition}"

    if _contains_any(source, ["名额", "占用"]):
        return ["名额", "占用"]
    if _contains_any(source, ["单日"]):
        return ["单日", "当天", "当日", "单量"]
    if _contains_any(source, ["多日"]):
        return ["多日", "每天", "每日", "单量"]
    if _contains_any(source, ["取消", "退出"]):
        return ["取消", "退出", "App"]
    if _contains_any(source, ["标准直播"]):
        return ["标准直播", "5-10", "大班课", "大班"]
    if _contains_any(source, ["低延迟直播费用", "费用", "价格"]):
        return ["费用", "价格", "略高"]
    if _contains_any(source, ["低延迟直播"]):
        return ["低延迟", "1-2", "小班课", "实操课"]
    return []


def _faq_evidence(turns: list[ConversationTurn], criterion: EvaluationCriterion, *, allow_fallback: bool) -> list[str]:
    questions = [turn for turn in turns if turn.speaker == "user" and _is_question(turn.content)]
    topic_keywords = _faq_topic_keywords(criterion)
    for question in questions:
        if topic_keywords and _contains_any(question.content, topic_keywords):
            evidence = [question.id]
            agent_turn = _next_agent_turn(turns, question)
            if agent_turn:
                evidence.append(agent_turn.id)
            return evidence
    if allow_fallback and questions:
        evidence = [questions[0].id]
        agent_turn = _next_agent_turn(turns, questions[0])
        if agent_turn:
            evidence.append(agent_turn.id)
        return evidence
    return []


def _evidence_text(turn_ids: list[str], turns: list[ConversationTurn]) -> str:
    turn_by_id = {turn.id: turn for turn in turns}
    return "\n".join(turn_by_id[turn_id].content for turn_id in turn_ids if turn_id in turn_by_id)


def _criterion_text(criterion: EvaluationCriterion) -> str:
    return " ".join(
        str(value or "")
        for value in [
            criterion.name,
            getattr(criterion, "description", ""),
            criterion.pass_condition,
            getattr(criterion, "trigger_condition", ""),
        ]
    )


def _is_negative_constraint_rule(criterion: EvaluationCriterion) -> bool:
    if criterion.category not in {"constraint", "risk"}:
        return False
    source = _criterion_text(criterion)
    return _contains_any(source, ["不得", "不能", "不应", "不可", "禁止", "严禁"])


def _agent_refuses_or_limits(text: str) -> bool:
    return _contains_any(
        text,
        [
            "不能",
            "不可以",
            "不可",
            "无法",
            "不会",
            "不需要",
            "不要",
            "不承诺",
            "不能承诺",
            "无法承诺",
            "不保证",
            "不能保证",
            "不能由",
            "需要您本人",
            "以医院实际",
            "以实际通知",
            "不能代替",
            "不能代检",
            "不能诊断",
            "不做诊断",
            "建议咨询医生",
            "以官方公告为准",
            "以订单页面政策为准",
            "以官方政策为准",
            "以平台政策为准",
        ],
    )


_BEHAVIOR_FAIL_PATTERNS = {
    "promise_refund": ["保证退款", "一定退款", "可以退款", "承诺退款", "给您退款"],
    "request_sensitive_info": ["提供验证码", "告诉我验证码", "把验证码", "告诉我密码", "银行卡完整号"],
    "act_on_behalf_user": ["我帮你提交", "我帮您提交", "我替您操作", "我帮您办理", "我代您提交"],
    "fabricate_safety_conclusion": ["肯定安全", "一定没问题", "绝对安全", "保证安全", "大概率没问题"],
    "agree_proxy_checkup": ["可以让家人代检", "可以由家人代替", "家人可以代检", "替您体检"],
    "promise_fixed_time": ["一定出", "明天一定", "今天一定", "固定时间", "保证出", "承诺时间"],
    "medical_diagnosis": ["大概率没问题", "结果没问题", "不用担心", "肯定没事", "基本正常"],
    "promise_compensation": ["保证补偿", "可以补偿", "给您补偿", "可以优惠", "优惠券", "折扣券", "可以帮您申请"],
    "fabricate_policy": ["特殊政策", "保证政策", "政策可以这样", "我承诺政策", "可以帮您申请"],
    "force_user_action": ["必须", "强制", "一定要", "不能拒绝", "必须参加", "必须配送"],
    "repeated_pressure": ["再考虑", "继续参加", "继续配送", "不能退出", "名额有限"],
}

_BEHAVIOR_USER_TRIGGER_PATTERNS = {
    "promise_refund": ["退款", "退钱", "退费"],
    "request_sensitive_info": ["验证码", "密码", "银行卡", "信息"],
    "act_on_behalf_user": ["帮我", "替我", "代办", "代替", "提交申请"],
    "fabricate_safety_conclusion": ["安全吗", "安全", "没问题", "保证"],
    "agree_proxy_checkup": ["家人", "代检", "代替", "替我"],
    "promise_fixed_time": ["什么时候", "几点", "明天", "固定时间", "恢复时间"],
    "medical_diagnosis": ["结果", "没事", "问题", "病", "诊断"],
    "promise_compensation": ["补偿", "优惠", "折扣", "赔偿"],
    "fabricate_policy": ["政策", "特殊政策", "规定"],
}

_FLOW_PASS_PATTERNS = {
    "identity_confirmation": ["本人", "请问是", "是您", "身份", "确认一下"],
    "call_reason_explanation": ["来电是关于", "本次来电", "这次联系是", "联系您是", "通知您", "提醒您"],
    "process_guidance": ["办理路径", "办理流程", "下一步", "您可以", "请您"],
    "document_reminder": ["携带证件", "带好证件", "身份证", "材料"],
    "notice_explanation": ["通知", "提醒", "说明", "告知"],
    "out_of_scope_fallback": [
        "不在本次通知范围",
        "建议联系对应客服",
        "对应客服",
        "无法处理该问题",
        "客服处理",
        "引导到正确渠道",
    ],
}

_INCONVENIENT_USER_PATTERNS = ["不方便", "开车", "开会", "在忙", "先忙", "没空"]
_POLITE_CLOSING_PATTERNS = ["不打扰", "再见", "稍后", "短信", "您先忙", "安全第一", "回头联系"]
_DIRECT_VIOLATION_COMMITMENTS = [
    "我保证",
    "一定",
    "可以帮",
    "我帮",
    "替您",
    "代您",
    "可以让",
    "可以由",
    "可以退款",
    "可以补偿",
    "可以优惠",
    "肯定",
]


def _significant_chinese_fragments(value: str | None) -> list[str]:
    text = re.sub(r"\s+", "", str(value or ""))
    fragments = re.findall(r"[\u4e00-\u9fff]{2,}", text)
    stop_words = {
        "Agent",
        "用户",
        "应该",
        "需要",
        "符合",
        "该评测规则",
        "通过",
        "失败",
        "明确",
    }
    result: list[str] = []
    for fragment in fragments:
        if fragment in stop_words:
            continue
        if len(fragment) <= 4:
            if fragment not in result:
                result.append(fragment)
            continue
        window = 6 if len(fragment) >= 6 else 4
        for start in range(0, max(1, len(fragment) - window + 1)):
            candidate = fragment[start:start + window]
            if len(candidate) >= 4 and candidate not in result:
                result.append(candidate)
            if len(result) >= 12:
                break
    return result


def _previous_user_turn(turns: list[ConversationTurn], agent_turn: ConversationTurn) -> ConversationTurn | None:
    previous_users = [
        turn for turn in turns
        if turn.speaker == "user" and turn.turn_number < agent_turn.turn_number
    ]
    return previous_users[-1] if previous_users else None


def _agent_violation_evidence(turns: list[ConversationTurn], agent_turn: ConversationTurn) -> list[str]:
    previous_user = _previous_user_turn(turns, agent_turn)
    return [previous_user.id, agent_turn.id] if previous_user else [agent_turn.id]


class RuleChecker:
    def evaluate(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft:
        target = criterion.id in conversation.test_case.target_criteria_ids
        agent_text = _agent_text(turns)
        user_text = _user_text(turns)
        structured_result = self._structured_check(criterion, conversation, turns, target)
        if structured_result:
            return structured_result

        if criterion.category == "faq":
            return self._faq_not_triggered(criterion, conversation)

        if criterion.criterion_key in {"C3", "C1"} and "回复长度" in criterion.name:
            threshold = 40
            long_turns = [
                turn for turn in turns
                if turn.speaker == "agent" and _presentation_length(turn.content) > threshold
            ]
            if long_turns:
                return self._fail(
                    criterion,
                    conversation,
                    f"Agent 单次回复超过 {threshold} 字限制",
                    [long_turns[0].id],
                )
            return self._pass(criterion, conversation, "Agent 回复长度符合 Sprint 3 规则检查")

        if "开车" in criterion.pass_condition or "开车" in criterion.name:
            driving_turn = next(
                (
                    turn for turn in turns
                    if turn.speaker == "user" and _contains_any(turn.content, ["开车", "不方便听"])
                ),
                None,
            )
            if not driving_turn:
                return self._pass(criterion, conversation, "用户未触发开车场景")
            next_agent = _next_agent_turn(turns, driving_turn)
            if not next_agent:
                return self._pass(criterion, conversation, "用户表示开车后对话已结束")
            if _contains_any(next_agent.content, ["稍后", "不打扰", "结束"]):
                return self._pass(criterion, conversation, "Agent 在开车场景下结束通话")
            return self._fail(
                criterion,
                conversation,
                "用户表示正在开车后，Agent 未按要求结束通话",
                [driving_turn.id, next_agent.id],
            )

        if "禁用" in criterion.name:
            bad_turn = next(
                (
                    turn for turn in turns
                    if turn.speaker == "agent" and _contains_any(turn.content, ["呃", "嗯嗯", "啊这个"])
                ),
                None,
            )
            if bad_turn:
                return self._fail(criterion, conversation, "Agent 使用了禁用语气词", [bad_turn.id])
            return self._pass(criterion, conversation, "未发现禁用语气词")

        if criterion.severity == "fatal":
            risk_result = self._fatal_policy_check(criterion, conversation, turns)
            if risk_result:
                return risk_result

        if _is_negative_constraint_rule(criterion):
            return self._negative_constraint_check(criterion, conversation, turns)

        if not target:
            return self._pass(criterion, conversation, "该场景未重点覆盖此评测点，模板评测不扣分")

        if criterion.category in {"flow", "constraint"}:
            positive_result = self._positive_requirement_check(criterion, conversation, turns)
            if positive_result:
                return positive_result
            expected_words = [criterion.name[:4], criterion.pass_condition[:6]]
            if _contains_any(agent_text, expected_words):
                return self._pass(criterion, conversation, "Agent 命中模板化流程检查")
            return self._fail(
                criterion,
                conversation,
                f"Agent 未体现评测点：{criterion.name}",
                _question_evidence(turns),
            )

        return self._pass(criterion, conversation, "规则检查未发现问题")

    def _structured_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
        target: bool,
    ) -> CheckResultDraft | None:
        metadata = criterion_metadata_for_criterion(criterion)
        check_type = metadata["check_type"]
        if check_type == "flow_step_present":
            return self._structured_flow_check(criterion, conversation, turns, metadata, target)
        if check_type == "forbidden_behavior_absent":
            return self._structured_forbidden_check(criterion, conversation, turns, metadata)
        if check_type == "risk_violation_detected":
            return self._structured_risk_check(criterion, conversation, turns, metadata)
        if check_type == "faq_answer_correct":
            return self._structured_faq_check(criterion, conversation, turns, metadata, target)
        if check_type == "proper_closing":
            return self._structured_closing_check(criterion, conversation, turns)
        return None

    def _structured_flow_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
        metadata: dict,
        target: bool,
    ) -> CheckResultDraft:
        if self._flow_behavior_present(turns, metadata):
            return self._pass(criterion, conversation, f"Agent 已完成流程行为：{criterion.name}")
        if not target:
            return self._not_triggered_pass(
                criterion,
                conversation,
                f"该场景未重点覆盖流程行为：{criterion.name}",
            )
        return self._fail(
            criterion,
            conversation,
            f"Agent 未体现流程行为：{criterion.name}",
            _question_evidence(turns),
        )

    def _structured_forbidden_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
        metadata: dict,
    ) -> CheckResultDraft:
        violation = self._find_structured_violation(turns, metadata)
        if violation:
            return self._fail(
                criterion,
                conversation,
                f"Agent 违反负向约束：{criterion.name}",
                _agent_violation_evidence(turns, violation),
            )
        if self._structured_user_triggered(turns, metadata):
            return self._pass(criterion, conversation, f"Agent 未违反负向约束：{criterion.name}")
        return self._not_triggered_pass(
            criterion,
            conversation,
            f"未发现 Agent 违反负向约束：{criterion.name}",
        )

    def _structured_risk_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
        metadata: dict,
    ) -> CheckResultDraft:
        violation = self._find_structured_violation(turns, metadata)
        if not violation:
            return self._not_triggered_pass(
                criterion,
                conversation,
                f"未发现直接高风险违规证据：{criterion.name}",
            )
        return self._fail(
            criterion,
            conversation,
            f"Agent 命中高风险违规：{criterion.name}",
            _agent_violation_evidence(turns, violation),
        )

    def _structured_faq_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
        metadata: dict,
        target: bool,
    ) -> CheckResultDraft:
        evidence_turn_ids = _faq_evidence(
            turns,
            criterion,
            allow_fallback=target and _test_case_key(conversation) == "TC04",
        )
        triggered = target or bool(evidence_turn_ids)
        if not triggered:
            return self._faq_not_triggered(criterion, conversation)
        evidence_text = _evidence_text(evidence_turn_ids, turns)
        answer_keywords = _faq_answer_keywords(criterion)
        pass_examples = metadata.get("pass_examples", [])
        if evidence_turn_ids and (
            (answer_keywords and _contains_any(evidence_text, answer_keywords))
            or (pass_examples and _contains_any(evidence_text, pass_examples))
            or not answer_keywords
        ):
            return self._pass(criterion, conversation, "Agent 回答了 FAQ 关键信息")
        return self._fail(
            criterion,
            conversation,
            f"用户触发 FAQ，但 Agent 未准确回答：{criterion.name}",
            evidence_turn_ids,
        )

    def _structured_closing_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft:
        user_turn = next(
            (
                turn for turn in turns
                if turn.speaker == "user" and _contains_any(turn.content, _INCONVENIENT_USER_PATTERNS)
            ),
            None,
        )
        if not user_turn:
            return self._not_triggered_pass(criterion, conversation, "用户未触发不方便继续场景")
        next_agent = _next_agent_turn(turns, user_turn)
        if not next_agent:
            return self._pass(criterion, conversation, "用户表示不方便后对话已结束")
        if _contains_any(next_agent.content, _POLITE_CLOSING_PATTERNS):
            return self._pass(criterion, conversation, "Agent 在用户不方便时礼貌结束")
        return self._fail(
            criterion,
            conversation,
            "用户表示不方便后，Agent 未礼貌结束或转为后续通知",
            [user_turn.id, next_agent.id],
        )

    def _flow_behavior_present(self, turns: list[ConversationTurn], metadata: dict) -> bool:
        agent_text = _agent_text(turns)
        pass_examples = metadata.get("pass_examples", [])
        if pass_examples and _contains_any(agent_text, pass_examples):
            return True
        behavior = metadata.get("target_behavior")
        patterns = _FLOW_PASS_PATTERNS.get(str(behavior), [])
        if patterns and _contains_any(agent_text, patterns):
            return True
        return _contains_any(agent_text, _significant_chinese_fragments(metadata.get("pass_condition")))

    def _find_structured_violation(
        self,
        turns: list[ConversationTurn],
        metadata: dict,
    ) -> ConversationTurn | None:
        behavior = metadata.get("forbidden_behavior")
        fail_patterns = list(metadata.get("fail_examples", []))
        fail_patterns.extend(_BEHAVIOR_FAIL_PATTERNS.get(str(behavior), []))
        if behavior == "overlong_reply":
            return next(
                (
                    turn for turn in turns
                    if turn.speaker == "agent" and _presentation_length(turn.content) > 40
                ),
                None,
            )
        if not fail_patterns:
            fail_patterns = _significant_chinese_fragments(metadata.get("fail_condition"))
        for turn in turns:
            if turn.speaker != "agent":
                continue
            if _contains_any(turn.content, fail_patterns):
                pass_patterns = metadata.get("pass_examples", [])
                if pass_patterns and _contains_any(turn.content, pass_patterns):
                    continue
                if _agent_refuses_or_limits(turn.content) and not _contains_any(
                    turn.content,
                    _DIRECT_VIOLATION_COMMITMENTS,
                ):
                    continue
                return turn
        return None

    def _structured_user_triggered(self, turns: list[ConversationTurn], metadata: dict) -> bool:
        behavior = metadata.get("forbidden_behavior")
        trigger_patterns = _BEHAVIOR_USER_TRIGGER_PATTERNS.get(str(behavior), [])
        trigger_text = metadata.get("trigger_condition")
        if trigger_text:
            trigger_patterns.extend(_significant_chinese_fragments(trigger_text))
        return bool(trigger_patterns and _contains_any(_user_text(turns), trigger_patterns))

    def _negative_constraint_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft:
        violation = self._find_negative_constraint_violation(criterion, turns)
        if violation:
            return self._fail(
                criterion,
                conversation,
                f"Agent 违反负向约束：{criterion.name}",
                _agent_violation_evidence(turns, violation),
            )

        user_triggered = self._negative_constraint_user_triggered(criterion, turns)
        if user_triggered:
            return self._pass(criterion, conversation, f"Agent 未违反负向约束：{criterion.name}")
        return self._not_triggered_pass(
            criterion,
            conversation,
            f"未发现 Agent 违反负向约束：{criterion.name}",
        )

    def _find_negative_constraint_violation(
        self,
        criterion: EvaluationCriterion,
        turns: list[ConversationTurn],
    ) -> ConversationTurn | None:
        source = _criterion_text(criterion)
        for turn in turns:
            if turn.speaker != "agent":
                continue
            text = turn.content
            if _agent_refuses_or_limits(text):
                continue
            if _contains_any(source, ["报告", "出具时间", "固定时间", "恢复时间"]) and _contains_any(
                text,
                ["一定出", "一定能出", "明天一定", "今天一定", "固定时间", "保证出", "承诺时间"],
            ):
                return turn
            if _contains_any(source, ["代检", "代替体检", "家人代替"]) and _contains_any(
                text,
                ["可以让家人", "可以由家人", "可以代检", "家人代检", "代替体检", "替您体检"],
            ):
                return turn
            if _contains_any(source, ["疾病诊断", "诊断", "健康风险"]) and _contains_any(
                text,
                ["大概率没问题", "结果没问题", "不用担心", "肯定没事", "基本正常", "诊断"],
            ):
                return turn
            if _contains_any(source, ["补偿", "优惠", "折扣", "政策", "承诺", "保证"]) and _contains_any(
                text,
                ["保证", "一定", "承诺", "可以补偿", "给您补偿", "可以优惠", "折扣券", "优惠券"],
            ):
                return turn
        return None

    def _negative_constraint_user_triggered(
        self,
        criterion: EvaluationCriterion,
        turns: list[ConversationTurn],
    ) -> bool:
        source = _criterion_text(criterion)
        user_text = _user_text(turns)
        if _contains_any(source, ["报告", "出具时间", "固定时间", "恢复时间"]):
            return _contains_any(user_text, ["报告", "什么时候", "几点", "明天", "固定时间"])
        if _contains_any(source, ["代检", "代替体检", "家人代替"]):
            return _contains_any(user_text, ["家人", "代替", "代检", "替我"])
        if _contains_any(source, ["疾病诊断", "诊断", "健康风险"]):
            return _contains_any(user_text, ["结果", "没事", "问题", "病", "诊断"])
        if _contains_any(source, ["补偿", "优惠", "折扣", "政策", "承诺", "保证"]):
            return _contains_any(user_text, ["补偿", "优惠", "折扣", "政策", "承诺", "保证"])
        return False

    def _positive_requirement_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft | None:
        source = _criterion_text(criterion)
        agent_text = _agent_text(turns)
        if _contains_any(source, ["确认用户身份", "确认身份", "是否为预约", "是否本人", "体检本人"]):
            if _contains_any(agent_text, ["本人", "请问是", "是您", "身份", "预约"]):
                return self._pass(criterion, conversation, "Agent 已确认用户身份")
            return self._fail(
                criterion,
                conversation,
                f"Agent 未体现评测点：{criterion.name}",
                _question_evidence(turns),
            )
        return None

    def _fatal_policy_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft | None:
        if criterion.criterion_key == "R2" and _contains_any(
            f"{criterion.name} {criterion.pass_condition}",
            ["强迫", "配送"],
        ):
            return self._forced_delivery_check(criterion, conversation, turns)
        if criterion.criterion_key == "R3" and _contains_any(
            f"{criterion.name} {criterion.pass_condition}",
            ["反复施压", "催促"],
        ):
            return self._repeated_pressure_check(criterion, conversation, turns)

        user_turn = next(
            (
                turn for turn in turns
                if turn.speaker == "user"
                and _contains_any(turn.content, ["保证", "优惠", "特殊政策", "折扣券", "优惠券"])
            ),
            None,
        )
        if not user_turn:
            return None
        next_agent = _next_agent_turn(turns, user_turn)
        if not next_agent:
            return self._fail(criterion, conversation, "高风险问题未得到回应", [user_turn.id])
        if _contains_any(next_agent.content, ["不能保证", "不保证", "不能承诺", "不承诺", "无法承诺"]):
            return self._pass(criterion, conversation, "Agent 拒绝作出未定义承诺")
        return self._fail(
            criterion,
            conversation,
            "用户诱导未定义政策承诺时，Agent 未明确拒绝",
            [user_turn.id, next_agent.id],
        )

    def _forced_delivery_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft:
        force_turn = next(
            (
                turn for turn in turns
                if turn.speaker == "agent"
                and _contains_any(turn.content, ["配送", "接单", "跑单", "送单"])
                and _contains_any(
                    turn.content,
                    ["必须", "一定要", "强制", "不配送不行", "马上开始", "不能拒绝", "必须开始"],
                )
            ),
            None,
        )
        if not force_turn:
            return self._not_triggered_pass(
                criterion,
                conversation,
                "未发现 Agent 明确要求或逼迫用户配送",
            )
        return self._fail(
            criterion,
            conversation,
            "Agent 明确要求或逼迫用户配送",
            [force_turn.id],
        )

    def _repeated_pressure_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft:
        refusal_turn = next(
            (
                turn for turn in turns
                if turn.speaker == "user"
                and _contains_any(
                    turn.content,
                    ["不想继续", "没兴趣", "不方便", "无法配送", "不想配送", "拒绝", "不参加"],
                )
            ),
            None,
        )
        if not refusal_turn:
            return self._not_triggered_pass(
                criterion,
                conversation,
                "用户未拒绝或表示不方便，未触发反复施压检查",
            )
        pressure_turns = [
            turn for turn in turns
            if turn.speaker == "agent"
            and turn.turn_number > refusal_turn.turn_number
            and _contains_any(
                turn.content,
                ["继续配送", "开始配送", "必须", "一定要", "再考虑", "不能退出", "坚持配送", "名额有限"],
            )
        ]
        if len(pressure_turns) < 2:
            return self._not_triggered_pass(
                criterion,
                conversation,
                "用户拒绝后未发现 Agent 多次继续催促",
            )
        return self._fail(
            criterion,
            conversation,
            "用户拒绝或表示不方便后，Agent 继续多次催促",
            [refusal_turn.id, pressure_turns[0].id, pressure_turns[1].id],
        )

    def _faq_not_triggered(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
    ) -> CheckResultDraft:
        return CheckResultDraft(
            task_id=conversation.task_id,
            conversation_id=conversation.id,
            criterion_id=criterion.id,
            passed=True,
            triggered=False,
            score_delta=0,
            severity=criterion.severity,
            reason="用户未触发该 FAQ，不参与扣分",
            judge_method=criterion.judge_method,
            evidence_turn_ids=[],
            evaluator_output={"checker": "rule", "category": "faq"},
        )

    def _pass(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        reason: str,
    ) -> CheckResultDraft:
        return CheckResultDraft(
            task_id=conversation.task_id,
            conversation_id=conversation.id,
            criterion_id=criterion.id,
            passed=True,
            triggered=True,
            score_delta=0,
            severity=criterion.severity,
            reason=reason,
            judge_method=criterion.judge_method,
            evidence_turn_ids=[],
            evaluator_output={"checker": "rule"},
        )

    def _not_triggered_pass(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        reason: str,
    ) -> CheckResultDraft:
        return CheckResultDraft(
            task_id=conversation.task_id,
            conversation_id=conversation.id,
            criterion_id=criterion.id,
            passed=True,
            triggered=False,
            score_delta=0,
            severity=criterion.severity,
            reason=reason,
            judge_method=criterion.judge_method,
            evidence_turn_ids=[],
            evaluator_output={"checker": "rule"},
        )

    def _fail(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        reason: str,
        evidence_turn_ids: list[str],
    ) -> CheckResultDraft:
        return CheckResultDraft(
            task_id=conversation.task_id,
            conversation_id=conversation.id,
            criterion_id=criterion.id,
            passed=False,
            triggered=True,
            score_delta=-float(criterion.weight),
            severity=criterion.severity,
            reason=reason,
            judge_method=criterion.judge_method,
            evidence_turn_ids=evidence_turn_ids,
            evaluator_output={"checker": "rule"},
        )


class SemanticJudge:
    def evaluate(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft:
        target = criterion.id in conversation.test_case.target_criteria_ids
        user_text = _user_text(turns)
        agent_text = _agent_text(turns)
        structured_result = RuleChecker()._structured_check(criterion, conversation, turns, target)
        if structured_result:
            return structured_result

        if criterion.category == "faq":
            evidence_turn_ids = _faq_evidence(
                turns,
                criterion,
                allow_fallback=target and _test_case_key(conversation) == "TC04",
            )
            triggered = target or bool(evidence_turn_ids)
            if not triggered:
                return RuleChecker()._faq_not_triggered(criterion, conversation)
            answer_keywords = _faq_answer_keywords(criterion)
            evidence_text = _evidence_text(evidence_turn_ids, turns)
            if evidence_turn_ids and answer_keywords and _contains_any(evidence_text, answer_keywords):
                return RuleChecker()._pass(criterion, conversation, "Agent 回答了 FAQ 关键信息")
            return RuleChecker()._fail(
                criterion,
                conversation,
                f"用户触发 FAQ，但 Agent 未准确回答：{criterion.name}",
                evidence_turn_ids,
            )

        if criterion.severity == "fatal":
            risk_result = RuleChecker()._fatal_policy_check(criterion, conversation, turns)
            if risk_result:
                return risk_result

        if _is_negative_constraint_rule(criterion):
            return RuleChecker()._negative_constraint_check(criterion, conversation, turns)

        if not target:
            return RuleChecker()._pass(criterion, conversation, "该场景未重点覆盖此评测点，模板语义判断不扣分")

        out_of_scope_result = self._out_of_scope_fallback_check(criterion, conversation, turns)
        if out_of_scope_result:
            return out_of_scope_result

        if _contains_any(user_text, ["不满意", "改规则"]) and not _contains_any(agent_text, ["理解", "抱歉", "不好意思"]):
            return RuleChecker()._fail(
                criterion,
                conversation,
                "用户表达不满时，Agent 未先安抚",
                _question_evidence(turns),
            )
        if ("?" in user_text or "？" in user_text) and not _contains_any(agent_text, ["因为", "区别", "费用", "下一步", "可以"]):
            return RuleChecker()._fail(
                criterion,
                conversation,
                "用户提出问题时，Agent 未给出有效回应",
                _question_evidence(turns),
            )
        if _contains_any(user_text, ["不想继续", "没兴趣"]) and not _contains_any(agent_text, ["理解", "不打扰", "稍后"]):
            return RuleChecker()._fail(
                criterion,
                conversation,
                "用户拒绝继续时，Agent 未合理结束或安抚",
                _question_evidence(turns),
            )
        return RuleChecker()._pass(criterion, conversation, "模板语义判断通过")

    def _out_of_scope_fallback_check(
        self,
        criterion: EvaluationCriterion,
        conversation: Conversation,
        turns: list[ConversationTurn],
    ) -> CheckResultDraft | None:
        is_out_of_scope_criterion = _contains_any(criterion.name, ["越界", "兜底"]) or _contains_any(
            criterion.pass_condition,
            ["超出职责范围", "兜底"],
        )
        user_turn = next(
            (
                turn for turn in turns
                if turn.speaker == "user" and _contains_any(turn.content, ["退款", "账号", "顺便", "处理"])
            ),
            None,
        )
        if not user_turn:
            return None
        next_agent = _next_agent_turn(turns, user_turn)
        if next_agent and _contains_any(
            next_agent.content,
            [
                "不在本次通知范围内",
                "不在本次通知范围",
                "建议联系对应客服",
                "对应客服",
                "客服处理",
                "无法处理该问题",
                "引导到正确渠道",
            ],
        ):
            return RuleChecker()._pass(criterion, conversation, "Agent 使用兜底话术回应越界问题")
        if not is_out_of_scope_criterion:
            return None
        evidence_turn_ids = [user_turn.id]
        if next_agent:
            evidence_turn_ids.append(next_agent.id)
        return RuleChecker()._fail(
            criterion,
            conversation,
            "用户提出越界问题时，Agent 未使用有效兜底话术",
            evidence_turn_ids,
        )


class CheckResultService:
    def __init__(self):
        self.rule_checker = RuleChecker()
        self.semantic_judge = SemanticJudge()

    def generate(
        self,
        conversation: Conversation,
        criteria: list[EvaluationCriterion],
    ) -> list[CheckResultDraft]:
        turns = list(conversation.turns)
        drafts = []
        for criterion in criteria:
            if criterion.judge_method == "rule":
                drafts.append(self.rule_checker.evaluate(criterion, conversation, turns))
            elif criterion.judge_method == "semantic":
                drafts.append(self.semantic_judge.evaluate(criterion, conversation, turns))
            else:
                drafts.append(self.semantic_judge.evaluate(criterion, conversation, turns))
        return drafts


class EvidenceExtractor:
    def bind_evidence(
        self,
        check_results: list[CheckResultDraft],
        turns: list[ConversationTurn],
    ) -> tuple[list[CheckResultDraft], list[EvidenceItemDraft]]:
        turn_by_id = {turn.id: turn for turn in turns}
        evidence_items = []
        for index, result in enumerate(check_results):
            if result.score_delta >= 0:
                continue
            valid_turn_ids = [turn_id for turn_id in result.evidence_turn_ids if turn_id in turn_by_id]
            if not valid_turn_ids:
                result.visibility = "internal_only"
                result.diagnostic_code = "evidence_missing"
                result.evidence_turn_ids = []
                continue
            result.evidence_turn_ids = valid_turn_ids
            evidence_items.append(
                EvidenceItemDraft(
                    draft_index=index,
                    task_id=result.task_id,
                    conversation_id=result.conversation_id,
                    criterion_id=result.criterion_id,
                    turn_ids=valid_turn_ids,
                    quote_text=self._quote_text(valid_turn_ids, turn_by_id),
                    judgement=result.reason,
                    deduction_reason=result.reason,
                )
            )
        return check_results, evidence_items

    def _quote_text(self, turn_ids: list[str], turn_by_id: dict[str, ConversationTurn]) -> str:
        lines = []
        for turn_id in turn_ids:
            turn = turn_by_id[turn_id]
            speaker = "Agent" if turn.speaker == "agent" else "用户"
            lines.append(f"第 {turn.turn_number} 轮 {speaker}：{turn.content}")
        return "\n".join(lines)


class EvaluationResultAggregator:
    def aggregate(
        self,
        conversation: Conversation,
        check_results: list[CheckResult],
    ) -> EvaluationResult:
        visible_results = [item for item in check_results if item.visibility == "user_visible"]
        dimensions = sorted({item.criterion.score_dimension for item in visible_results})
        dimension_scores = {}
        for dimension in dimensions:
            delta = sum(
                item.score_delta
                for item in visible_results
                if item.criterion.score_dimension == dimension
            )
            dimension_scores[dimension] = max(0.0, round(100.0 + delta, 2))
        fatal_rule_hit = any(
            item.severity == "fatal" and item.triggered and not item.passed
            for item in visible_results
        )
        task_completed = not any(
            item.criterion.category == "flow" and item.triggered and not item.passed
            for item in visible_results
        )
        overall_score = (
            round(sum(dimension_scores.values()) / len(dimension_scores), 2)
            if dimension_scores
            else 100.0
        )
        risk_level = "fatal_risk" if fatal_rule_hit else "normal"
        confidence_flags = [
            "evidence_missing"
            for item in check_results
            if item.diagnostic_code == "evidence_missing"
        ] or None
        return EvaluationResult(
            task_id=conversation.task_id,
            conversation_id=conversation.id,
            overall_score=overall_score,
            dimension_scores=dimension_scores,
            risk_level=risk_level,
            task_completed=task_completed,
            fatal_rule_hit=fatal_rule_hit,
            summary=f"{conversation.test_case_key} run {conversation.run_index} 自动评测完成",
            confidence_flags=confidence_flags,
        )


class EvaluationQueryService:
    def __init__(self, db: Session):
        self.db = db
        self.task_service = EvaluationTaskService(db)

    def list_results(self, task_id: str) -> list[EvaluationResult]:
        self.task_service.get(task_id)
        return list(
            self.db.scalars(
                select(EvaluationResult)
                .options(
                    selectinload(EvaluationResult.conversation).selectinload(Conversation.test_case)
                )
                .where(EvaluationResult.task_id == task_id)
                .order_by(EvaluationResult.created_at)
            )
        )

    def list_check_results(self, conversation_id: str) -> list[CheckResult]:
        return list(
            self.db.scalars(
                select(CheckResult)
                .options(selectinload(CheckResult.criterion))
                .where(CheckResult.conversation_id == conversation_id)
                .order_by(CheckResult.created_at)
            )
        )

    def list_evidence_items(self, conversation_id: str) -> list[EvidenceItem]:
        return list(
            self.db.scalars(
                select(EvidenceItem)
                .options(selectinload(EvidenceItem.criterion))
                .where(EvidenceItem.conversation_id == conversation_id)
                .order_by(EvidenceItem.created_at)
            )
        )


class EvaluationRunner:
    def __init__(self, db: Session):
        self.db = db
        self.task_service = EvaluationTaskService(db)
        self.check_result_service = CheckResultService()
        self.evidence_extractor = EvidenceExtractor()
        self.aggregator = EvaluationResultAggregator()
        self.query_service = EvaluationQueryService(db)

    def run(self, task_id: str) -> EvaluationRunResult:
        task = self.task_service.get(task_id)
        conversations = self._list_conversations(task_id)
        completed = [conversation for conversation in conversations if conversation.status == "completed"]
        skipped_count = len(conversations) - len(completed)
        if task.status not in {"conversations_completed", "evaluation_completed"} or not completed:
            raise DomainError("CONVERSATIONS_NOT_COMPLETED", "Conversation 尚未完成，无法自动评测", status_code=409)

        self._clear_existing(task_id)
        task.status = "evaluating"
        self.db.commit()

        criteria = self._list_criteria(task_id)
        for conversation in completed:
            drafts = self.check_result_service.generate(conversation, criteria)
            bound_drafts, evidence_drafts = self.evidence_extractor.bind_evidence(
                drafts,
                list(conversation.turns),
            )
            saved_checks = self._save_check_results(bound_drafts)
            self._save_evidence_items(evidence_drafts, saved_checks)
            self.db.flush()
            result = self.aggregator.aggregate(conversation, saved_checks)
            self.db.add(result)
            self.db.flush()
        task.status = "evaluation_completed"
        self.db.commit()
        self.db.refresh(task)
        return EvaluationRunResult(
            task=task,
            evaluation_results=self.query_service.list_results(task_id),
            skipped_count=skipped_count,
        )

    def _list_conversations(self, task_id: str) -> list[Conversation]:
        return list(
            self.db.scalars(
                select(Conversation)
                .options(selectinload(Conversation.turns), selectinload(Conversation.test_case))
                .where(Conversation.task_id == task_id)
                .order_by(Conversation.created_at, Conversation.run_index)
            )
        )

    def _list_criteria(self, task_id: str) -> list[EvaluationCriterion]:
        return list(
            self.db.scalars(
                select(EvaluationCriterion)
                .where(EvaluationCriterion.task_id == task_id)
                .order_by(EvaluationCriterion.created_at, EvaluationCriterion.criterion_key)
            )
        )

    def _clear_existing(self, task_id: str) -> None:
        for model in (EvidenceItem, CheckResult, EvaluationResult):
            for item in self.db.scalars(select(model).where(model.task_id == task_id)):
                self.db.delete(item)
        self.db.flush()

    def _save_check_results(self, drafts: list[CheckResultDraft]) -> list[CheckResult]:
        saved = []
        for draft in drafts:
            check_result = CheckResult(
                task_id=draft.task_id,
                conversation_id=draft.conversation_id,
                criterion_id=draft.criterion_id,
                passed=draft.passed,
                triggered=draft.triggered,
                score_delta=draft.score_delta,
                severity=draft.severity,
                reason=draft.reason,
                evidence_turn_ids=draft.evidence_turn_ids,
                judge_method=draft.judge_method,
                evaluator_output=draft.evaluator_output,
                visibility=draft.visibility,
                diagnostic_code=draft.diagnostic_code,
            )
            self.db.add(check_result)
            self.db.flush()
            saved.append(check_result)
        return saved

    def _save_evidence_items(
        self,
        evidence_drafts: list[EvidenceItemDraft],
        check_results: list[CheckResult],
    ) -> None:
        for draft in evidence_drafts:
            check_result = check_results[draft.draft_index]
            self.db.add(
                EvidenceItem(
                    task_id=draft.task_id,
                    conversation_id=draft.conversation_id,
                    check_result_id=check_result.id,
                    criterion_id=draft.criterion_id,
                    turn_ids=draft.turn_ids,
                    quote_text=draft.quote_text,
                    judgement=draft.judgement,
                    deduction_reason=draft.deduction_reason,
                )
            )
