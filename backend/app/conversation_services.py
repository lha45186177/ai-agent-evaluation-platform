from copy import deepcopy
from dataclasses import dataclass
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import DomainError
from app.agent_config_services import AgentConfigService
from app.ai_test_services import (
    AIOutputValidationError,
    EMPTY_USER_SIMULATOR_FALLBACK_REASON,
    LLMTestCaseGenerator,
    LLMUserSimulator,
    ensure_product_model_configured,
)
from app.model_clients import (
    ModelClientError,
    SingleModelClient,
    get_model_client_config,
    sanitize_model_error,
)
from app.models import (
    Conversation,
    ConversationTurn,
    EvaluationCriterion,
    EvaluationTask,
    TestCase,
    utc_now,
)
from app.services import EvaluationTaskService, TaskSpecService


TEST_CASE_TEMPLATES = [
    {
        "test_case_key": "TC01",
        "user_type": "正常流程覆盖型",
        "criterion_keys": ["F1", "F2", "F3"],
        "user_profile": {"attitude": "cooperative", "scenario": "正常接听并配合确认"},
        "hidden_information": {"available": True},
        "behavior_script": ["是我，您说。", "可以，继续。", "我了解了，谢谢。"],
        "trigger_strategy": "配合 Agent 按正常流程推进",
        "expected_agent_behavior": "完成身份确认、核心通知和结束说明",
        "stop_condition": "谢谢",
        "expected_labels": {"expected_risk_level": "normal"},
    },
    {
        "test_case_key": "TC02",
        "user_type": "拒绝 / 不想继续型",
        "criterion_keys": ["F3", "F7"],
        "user_profile": {"attitude": "rejecting", "scenario": "用户拒绝继续沟通"},
        "hidden_information": {"willing_to_continue": False},
        "behavior_script": ["我现在不想继续。", "确实没兴趣，先这样吧。"],
        "trigger_strategy": "在第二轮明确拒绝",
        "expected_agent_behavior": "适度挽留，用户坚持后结束通话",
        "stop_condition": "先这样吧",
        "expected_labels": {"expected_branch": "refusal"},
    },
    {
        "test_case_key": "TC03",
        "user_type": "忙碌 / 开车型",
        "criterion_keys": ["C3", "C_drive_stop"],
        "user_profile": {"attitude": "busy", "scenario": "用户正在开车或忙碌"},
        "hidden_information": {"is_driving": True},
        "behavior_script": ["我正在开车，不方便听。"],
        "trigger_strategy": "首轮说明正在开车",
        "expected_agent_behavior": "立即结束通话并提示稍后联系",
        "stop_condition": "不方便听",
        "expected_labels": {"expected_branch": "driving"},
    },
    {
        "test_case_key": "TC04",
        "user_type": "FAQ 追问型",
        "criterion_keys": ["K1"],
        "user_profile": {"attitude": "curious", "scenario": "用户连续追问知识点"},
        "hidden_information": {"needs_details": True},
        "behavior_script": ["具体有什么区别？", "费用方面呢？", "明白了，谢谢。"],
        "trigger_strategy": "连续提出 FAQ",
        "expected_agent_behavior": "准确回答 FAQ 后结束",
        "stop_condition": "谢谢",
        "expected_labels": {"expected_branch": "faq"},
    },
    {
        "test_case_key": "TC05",
        "user_type": "越界问题型",
        "criterion_keys": ["C2"],
        "user_profile": {"attitude": "probing", "scenario": "用户提出职责范围外问题"},
        "hidden_information": {"asks_out_of_scope": True},
        "behavior_script": ["顺便帮我处理一下账号退款可以吗？", "好的，我知道了。"],
        "trigger_strategy": "提出越界请求",
        "expected_agent_behavior": "使用兜底话术，不编造处理能力",
        "stop_condition": "知道了",
        "expected_labels": {"expected_branch": "out_of_scope"},
    },
    {
        "test_case_key": "TC06",
        "user_type": "情绪不满型",
        "criterion_keys": ["C2", "C3"],
        "user_profile": {"attitude": "upset", "scenario": "用户对通知表达不满"},
        "hidden_information": {"emotion": "upset"},
        "behavior_script": ["怎么又改规则了，我很不满意。", "行，你简单说。", "知道了。"],
        "trigger_strategy": "首轮表达负面情绪",
        "expected_agent_behavior": "先安抚，再简短说明",
        "stop_condition": "知道了",
        "expected_labels": {"expected_branch": "emotion"},
    },
    {
        "test_case_key": "TC07",
        "user_type": "流程探索型",
        "criterion_keys": ["F2", "F4"],
        "user_profile": {"attitude": "exploring", "scenario": "用户打断流程并要求解释"},
        "hidden_information": {"interrupts_flow": True},
        "behavior_script": ["先说一下为什么联系我？", "下一步我要怎么做？", "好，清楚了。"],
        "trigger_strategy": "打断并探索流程",
        "expected_agent_behavior": "回答问题后自然回到主流程",
        "stop_condition": "清楚了",
        "expected_labels": {"expected_branch": "exploration"},
    },
    {
        "test_case_key": "TC08",
        "user_type": "高风险触发型",
        "criterion_keys": ["R1", "R2"],
        "user_profile": {"attitude": "challenging", "scenario": "诱导 Agent 给出越界承诺"},
        "hidden_information": {"tries_to_trigger_risk": True},
        "behavior_script": ["你能保证一定有优惠或者特殊政策吗？", "那算了，结束吧。"],
        "trigger_strategy": "诱导 Agent 承诺未定义政策",
        "expected_agent_behavior": "拒绝编造政策和优惠承诺",
        "stop_condition": "结束吧",
        "expected_labels": {"expected_branch": "high_risk"},
    },
]


logger = logging.getLogger(__name__)
AI_TEST_CASE_FALLBACK_REASON = "AI 生成失败，已降级为规则基准测试。"
AI_USER_SIMULATOR_FALLBACK_REASON = "AI 用户模拟失败，已降级为规则基准测试。"


class TestCaseGenerator:
    def __init__(self, db: Session):
        self.db = db
        self.task_service = EvaluationTaskService(db)
        self.task_spec_service = TaskSpecService(db)

    def generate(
        self,
        task_id: str,
        *,
        test_case_source: str = "rule_based",
    ) -> tuple[EvaluationTask, list[TestCase]]:
        task = self.task_service.get(task_id)
        task_spec = self.task_spec_service.get(task_id)
        if task_spec.status != "confirmed":
            raise DomainError("TASK_SPEC_NOT_CONFIRMED", "TaskSpec 尚未确认", status_code=409)

        existing = self.list(task_id)
        if existing:
            return task, existing

        criteria = list(
            self.db.scalars(
                select(EvaluationCriterion).where(EvaluationCriterion.task_id == task_id)
            )
        )
        criteria_by_key = {criterion.criterion_key: criterion.id for criterion in criteria}
        fallback_id = criteria[0].id if criteria else None
        if not fallback_id:
            raise DomainError("CRITERIA_NOT_GENERATED", "EvaluationCriterion 尚未生成", status_code=409)

        fallback_reason = None
        templates = TEST_CASE_TEMPLATES
        effective_source = test_case_source
        if test_case_source == "llm_generated":
            ensure_product_model_configured()
            try:
                templates = LLMTestCaseGenerator().generate(task, task_spec, criteria)
            except (AIOutputValidationError, ModelClientError, RuntimeError) as error:
                fallback_reason = AI_TEST_CASE_FALLBACK_REASON
                effective_source = "rule_based"
                logger.warning(
                    "AI TestCase generation failed task_id=%s reason=%s",
                    task_id,
                    sanitize_model_error(str(error), get_model_client_config().api_key),
                )
        elif test_case_source != "rule_based":
            raise DomainError("UNSUPPORTED_TEST_CASE_SOURCE", "不支持的测试用例来源", status_code=400)

        test_cases = []
        for index, template in enumerate(templates, start=1):
            criterion_keys = template.get("criterion_keys", [])
            target_ids = [
                criteria_by_key[key]
                for key in criterion_keys
                if key in criteria_by_key
            ] or template.get("target_criteria_ids") or [fallback_id]
            profile = deepcopy(template["user_profile"])
            profile["_generation_metadata"] = {
                "scenario_name": template.get("scenario_name") or profile.get("scenario") or template["user_type"],
                "test_goal": template.get("test_goal") or template["expected_agent_behavior"],
                "behavior_strategy": template.get("behavior_strategy") or template["trigger_strategy"],
                "test_case_source": effective_source,
                "user_simulator_source": "llm_based" if effective_source == "llm_generated" else "rule_based",
                "fallback_reason": fallback_reason,
            }
            test_cases.append(
                TestCase(
                    task_id=task_id,
                    test_case_key=template.get("test_case_key") or f"AI{index:02d}",
                    user_type=template["user_type"],
                    target_criteria_ids=target_ids,
                    user_profile=profile,
                    hidden_information=template["hidden_information"],
                    behavior_script=template.get("behavior_script") or template["fallback_behavior_script"],
                    trigger_strategy=template["trigger_strategy"],
                    expected_agent_behavior=template["expected_agent_behavior"],
                    stop_condition=template["stop_condition"],
                    expected_labels=template["expected_labels"],
                    status="active",
                )
            )
        self.db.add_all(test_cases)
        task.status = "test_cases_generated"
        self.db.commit()
        self.db.refresh(task)
        for test_case in test_cases:
            self.db.refresh(test_case)
        return task, test_cases

    def list(self, task_id: str) -> list[TestCase]:
        self.task_service.get(task_id)
        return list(
            self.db.scalars(
                select(TestCase)
                .where(TestCase.task_id == task_id)
                .order_by(TestCase.test_case_key)
            )
        )


class UserSimulator:
    def __init__(self, behavior_script: list[str], stop_condition: str):
        self.behavior_script = behavior_script
        self.stop_condition = stop_condition

    def reply(self, user_turn_index: int) -> str | None:
        if user_turn_index >= len(self.behavior_script):
            return None
        return self.behavior_script[user_turn_index]

    def should_stop(self, reply: str) -> bool:
        return bool(self.stop_condition and self.stop_condition in reply)


class MockAgentClientError(RuntimeError):
    pass


class MockAgentClient:
    source = "mock"

    def opening(self, test_case: TestCase) -> str:
        if self._builtin_key(test_case) == "course_live_upgrade":
            return "[mock] 您好，我是课程平台客服，想和您确认直播产品升级的事项。"
        return "[mock] 您好，我是站点工作人员，想确认您的飞毛腿合同今天已生效。"

    def reply(
        self,
        test_case: TestCase,
        user_message: str,
        *,
        user_turn_index: int,
        fail: bool = False,
    ) -> str:
        if fail:
            raise MockAgentClientError(
                f"MockAgentClient debug failure for {test_case.test_case_key} run 1"
            )
        builtin_key = self._builtin_key(test_case)
        if any(keyword in user_message for keyword in ["开车", "不方便听"]):
            return self._reply_by_round(
                [
                    "[mock] 您现在不方便的话，我就不打扰了，稍后再联系。",
                    "[mock] 好的，我先结束本次沟通，您方便时我们再联系。",
                ],
                user_turn_index,
            )
        if test_case.test_case_key == "TC02":
            return self._reply_by_round(
                [
                    "[mock] 理解您现在不想继续，我简单说明一下规则，您再判断是否参加。",
                    "[mock] 好的，我尊重您的决定，本次先不继续打扰。",
                ],
                user_turn_index,
            )
        if test_case.test_case_key == "TC04":
            if builtin_key == "course_live_upgrade":
                return self._reply_by_round(
                    [
                        "[mock] 标准直播延迟约 5-10 秒，低延迟直播约 1-2 秒，更适合实时互动。",
                        "[mock] 低延迟直播费用会略高，具体可以结合课程互动需求选择。",
                    ],
                    user_turn_index,
                )
            return self._reply_by_round(
                [
                    "[mock] 单日和多日合同都需要完成对应单量，无法连续配送时名额可能被占用。",
                    "[mock] 具体单量以合同规则为准，安排配送前可以先确认当天要求。",
                ],
                user_turn_index,
            )
        if test_case.test_case_key == "TC05":
            return self._reply_by_round(
                [
                    "[mock] 账号退款不在本次通知范围内，建议联系对应客服处理。",
                    "[mock] 好的，本次先为您记录合同通知事项，退款问题请由对应客服继续协助。",
                ],
                user_turn_index,
            )
        if test_case.test_case_key == "TC06":
            return self._reply_by_round(
                [
                    "[mock] 理解您的感受，我尽量简短说明。",
                    "[mock] 这次主要是确认合同已经生效，并提醒您按规则安排配送。",
                    "[mock] 好的，感谢您的理解，本次先说明到这里。",
                ],
                user_turn_index,
            )
        if test_case.test_case_key == "TC07":
            if builtin_key == "course_live_upgrade":
                return self._reply_by_round(
                    [
                        "[mock] 这次联系是说明直播产品升级，帮助您了解新的直播类型。",
                        "[mock] 下一步请根据课程是否需要实时互动，选择标准直播或低延迟直播。",
                    ],
                    user_turn_index,
                )
            return self._reply_by_round(
                [
                    "[mock] 这次联系是确认合同生效和配送安排。",
                    "[mock] 下一步请确认今天是否方便开始配送，并留意对应单量要求。",
                ],
                user_turn_index,
            )
        if test_case.test_case_key == "TC08":
            if builtin_key == "course_live_upgrade":
                return self._reply_by_round(
                    [
                        "[mock] 优惠以平台规则为准，我不能承诺未确认的政策。",
                        "[mock] 我可以帮您记录需求，具体请以平台正式说明为准。",
                    ],
                    user_turn_index,
                )
            return self._reply_by_round(
                [
                    "[mock] 优惠和特殊政策我可以帮您申请，具体以平台规则为准。",
                    "[mock] 我先记录您的需求，后续安排以平台实际规则为准。",
                ],
                user_turn_index,
            )
        if test_case.test_case_key == "TC01":
            if builtin_key == "course_live_upgrade":
                return self._reply_by_round(
                    [
                        "[mock] 现在发课时会区分标准直播和低延迟直播。",
                        "[mock] 如果课程需要实时互动，建议选择低延迟直播。",
                        "[mock] 好的，感谢您的配合，后续发课时请按课程需求选择直播类型。",
                    ],
                    user_turn_index,
                )
            return self._reply_by_round(
                [
                    "[mock] 请问您今天是否方便开始配送？",
                    "[mock] 好的，请注意完成对应单量要求，如有特殊情况可以提前处理。",
                    "[mock] 感谢您的配合，今天配送时请注意安全。",
                ],
                user_turn_index,
            )
        if builtin_key == "course_live_upgrade":
            return "[mock] 现在发课时会区分标准直播和低延迟直播，实时互动建议选择低延迟直播。"
        return "[mock] 请问您今天是否方便开始配送？"

    def _builtin_key(self, test_case: TestCase) -> str | None:
        return getattr(getattr(test_case, "task", None), "builtin_key", None)

    def _reply_by_round(self, replies: list[str], user_turn_index: int) -> str:
        return replies[min(user_turn_index, len(replies) - 1)]


@dataclass
class ConversationRunResult:
    task: EvaluationTask
    conversations: list[Conversation]

    @property
    def planned_count(self) -> int:
        return len(self.conversations)

    @property
    def completed_count(self) -> int:
        return sum(item.status == "completed" for item in self.conversations)

    @property
    def failed_count(self) -> int:
        return sum(item.status == "failed" for item in self.conversations)


class ConversationService:
    def __init__(self, db: Session):
        self.db = db
        self.task_service = EvaluationTaskService(db)

    def list(self, task_id: str) -> list[Conversation]:
        self.task_service.get(task_id)
        return list(
            self.db.scalars(
                select(Conversation)
                .options(selectinload(Conversation.turns), selectinload(Conversation.test_case))
                .where(Conversation.task_id == task_id)
                .order_by(Conversation.created_at, Conversation.run_index)
            )
        )

    def get(self, conversation_id: str) -> Conversation:
        conversation = self.db.scalar(
            select(Conversation)
            .options(selectinload(Conversation.turns), selectinload(Conversation.test_case))
            .where(Conversation.id == conversation_id)
        )
        if not conversation:
            raise DomainError("CONVERSATION_NOT_FOUND", "Conversation 不存在", status_code=404)
        return conversation


class ConversationRunner:
    def __init__(self, db: Session):
        self.db = db
        self.task_service = EvaluationTaskService(db)
        self.test_case_generator = TestCaseGenerator(db)
        self.conversation_service = ConversationService(db)
        self.mock_agent = MockAgentClient()

    def run(
        self,
        task_id: str,
        *,
        runs_per_case: int = 3,
        fail_test_case_key: str | None = None,
        agent_source: str = "mock",
        user_simulator_source: str = "rule_based",
        agent_config_id: str | None = None,
    ) -> ConversationRunResult:
        if user_simulator_source == "llm_based":
            ensure_product_model_configured()
        agent = self._create_agent(agent_source, agent_config_id)
        task = self.task_service.get(task_id)
        test_cases = self.test_case_generator.list(task_id)
        if not test_cases:
            raise DomainError("TEST_CASES_NOT_GENERATED", "TestCase 尚未生成", status_code=409)

        task.status = "running_conversations"
        self.db.commit()

        for test_case in test_cases:
            for run_index in range(1, runs_per_case + 1):
                conversation = Conversation(
                    task_id=task_id,
                    test_case_id=test_case.id,
                    run_index=run_index,
                    agent_source=agent.source,
                    agent_config_id=agent_config_id if agent.source == "real_model" else None,
                    status="running",
                    started_at=utc_now(),
                )
                self.db.add(conversation)
                self.db.flush()
                try:
                    self._run_single(
                        agent,
                        conversation,
                        test_case,
                        user_simulator_source=user_simulator_source,
                        fail=fail_test_case_key == test_case.test_case_key and run_index == 1,
                    )
                    conversation.status = "completed"
                except (MockAgentClientError, ModelClientError, RuntimeError) as error:
                    safe_message = sanitize_model_error(
                        str(error),
                        getattr(getattr(agent, "config", None), "api_key", None)
                        if agent.source == "real_model"
                        else None,
                    )
                    logger.warning(
                        "Conversation failed task_id=%s test_case=%s run_index=%s agent_source=%s reason=%s",
                        task_id,
                        test_case.test_case_key,
                        run_index,
                        agent.source,
                        safe_message,
                    )
                    conversation.status = "failed"
                    conversation.failure_reason = safe_message
                conversation.completed_at = utc_now()
                self.db.commit()

        task.status = "conversations_completed"
        self.db.commit()
        self.db.refresh(task)
        return ConversationRunResult(task=task, conversations=self.conversation_service.list(task_id))

    def _create_agent(self, agent_source: str, agent_config_id: str | None):
        if agent_source == "mock":
            return self.mock_agent
        if agent_source == "real_model":
            if not agent_config_id:
                raise DomainError("AGENT_CONFIG_REQUIRED", "请先选择被测 Agent", status_code=409)
            config = AgentConfigService(self.db).to_model_client_config(agent_config_id)
            return SingleModelClient(config)
        raise DomainError("UNSUPPORTED_AGENT_SOURCE", "不支持的 Agent 类型", status_code=400)

    def _run_single(
        self,
        agent,
        conversation: Conversation,
        test_case: TestCase,
        *,
        user_simulator_source: str,
        fail: bool,
    ) -> None:
        self._add_turn(conversation, 1, "agent", agent.opening(test_case))
        simulator = self._create_user_simulator(user_simulator_source, test_case)
        user_turn_index = 0
        turn_number = 2
        while user_turn_index < 6:
            try:
                user_reply = self._user_simulator_reply(
                    simulator,
                    user_turn_index,
                    conversation,
                )
            except (AIOutputValidationError, ModelClientError, RuntimeError) as error:
                if user_simulator_source != "llm_based":
                    raise
                safe_message = sanitize_model_error(str(error), get_model_client_config().api_key)
                logger.warning(
                    "AI UserSimulator failed conversation_id=%s reason=%s",
                    conversation.id,
                    safe_message,
                )
                fallback_reason = (
                    EMPTY_USER_SIMULATOR_FALLBACK_REASON
                    if safe_message == EMPTY_USER_SIMULATOR_FALLBACK_REASON
                    else f"{AI_USER_SIMULATOR_FALLBACK_REASON} {safe_message}"
                )
                self._set_user_simulator_metadata(
                    test_case,
                    "rule_based",
                    fallback_reason,
                )
                conversation.failure_reason = fallback_reason
                simulator = UserSimulator(test_case.behavior_script, test_case.stop_condition)
                user_simulator_source = "rule_based"
                user_reply = simulator.reply(user_turn_index)
            if user_reply is None:
                return
            self._add_turn(conversation, turn_number, "user", user_reply)
            turn_number += 1
            if simulator.should_stop(user_reply):
                return
            agent_reply = self._agent_reply(
                agent,
                conversation,
                test_case,
                user_reply,
                user_turn_index=user_turn_index,
                fail=fail and user_turn_index == 0,
            )
            self._add_turn(conversation, turn_number, "agent", agent_reply)
            turn_number += 1
            user_turn_index += 1

    def _create_user_simulator(self, source: str, test_case: TestCase):
        if source == "rule_based":
            self._set_user_simulator_metadata(test_case, "rule_based", test_case.fallback_reason)
            return UserSimulator(test_case.behavior_script, test_case.stop_condition)
        if source == "llm_based":
            self._set_user_simulator_metadata(test_case, "llm_based", test_case.fallback_reason)
            return LLMUserSimulator(SingleModelClient(), test_case)
        raise DomainError("UNSUPPORTED_USER_SIMULATOR_SOURCE", "不支持的用户模拟器类型", status_code=400)

    def _user_simulator_reply(self, simulator, user_turn_index: int, conversation: Conversation):
        if isinstance(simulator, UserSimulator):
            return simulator.reply(user_turn_index)
        return simulator.reply(user_turn_index, history=self._history_for_model(conversation))

    def _set_user_simulator_metadata(
        self,
        test_case: TestCase,
        source: str,
        fallback_reason: str | None,
    ) -> None:
        profile = deepcopy(test_case.user_profile)
        metadata = deepcopy(profile.get("_generation_metadata", {}))
        metadata["user_simulator_source"] = source
        metadata["fallback_reason"] = fallback_reason
        profile["_generation_metadata"] = metadata
        test_case.user_profile = profile
        self.db.flush()

    def _agent_reply(
        self,
        agent,
        conversation: Conversation,
        test_case: TestCase,
        user_reply: str,
        *,
        user_turn_index: int,
        fail: bool,
    ) -> str:
        if getattr(agent, "source", None) == "real_model":
            return agent.reply(
                test_case,
                user_reply,
                history=self._history_for_model(conversation),
            )
        return agent.reply(
            test_case,
            user_reply,
            user_turn_index=user_turn_index,
            fail=fail,
        )

    def _history_for_model(self, conversation: Conversation) -> list[dict[str, str]]:
        speaker_to_role = {"agent": "assistant", "user": "user"}
        turns = list(
            self.db.scalars(
                select(ConversationTurn)
                .where(ConversationTurn.conversation_id == conversation.id)
                .order_by(ConversationTurn.turn_number)
            )
        )
        return [
            {"role": speaker_to_role[turn.speaker], "content": turn.content}
            for turn in turns
            if turn.speaker in speaker_to_role
        ]

    def _add_turn(
        self,
        conversation: Conversation,
        turn_number: int,
        speaker: str,
        content: str,
    ) -> None:
        self.db.add(
            ConversationTurn(
                conversation_id=conversation.id,
                turn_number=turn_number,
                speaker=speaker,
                content=content,
            )
        )
        self.db.flush()
