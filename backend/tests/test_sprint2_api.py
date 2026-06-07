import pytest
from types import SimpleNamespace


BUILTIN_KEYS = {
    "delivery_contract_notice",
    "course_live_upgrade",
}

EXPECTED_USER_TYPES = {
    "正常流程覆盖型",
    "拒绝 / 不想继续型",
    "忙碌 / 开车型",
    "FAQ 追问型",
    "越界问题型",
    "情绪不满型",
    "流程探索型",
    "高风险触发型",
}


def prepare_confirmed_task(client, builtin_key="delivery_contract_notice"):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": f"{builtin_key} Sprint 2 test",
            "source_type": "builtin",
            "builtin_key": builtin_key,
        },
    ).json()
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec/confirm")
    return task


@pytest.mark.parametrize("builtin_key", sorted(BUILTIN_KEYS))
def test_each_builtin_task_generates_eight_test_cases(client, builtin_key):
    task = prepare_confirmed_task(client, builtin_key)

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")

    assert response.status_code == 201
    result = response.json()
    assert result["task"]["status"] == "test_cases_generated"
    assert result["generated_count"] == 8
    assert len(result["test_cases"]) == 8
    assert {item["test_case_key"] for item in result["test_cases"]} == {
        "TC01", "TC02", "TC03", "TC04", "TC05", "TC06", "TC07", "TC08",
    }
    assert {item["user_type"] for item in result["test_cases"]} == EXPECTED_USER_TYPES
    assert all(item["target_criteria_ids"] for item in result["test_cases"])
    assert all(item["behavior_script"] for item in result["test_cases"])
    assert all(item["expected_labels"] for item in result["test_cases"])

    saved = client.get(f"/api/v1/evaluation-tasks/{task['id']}/test-cases")
    assert saved.status_code == 200
    assert len(saved.json()) == 8


def test_default_run_persists_twenty_four_completed_conversations_with_turns(client):
    task = prepare_confirmed_task(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/conversations:run", json={})

    assert response.status_code == 201
    result = response.json()
    assert result["task"]["status"] == "conversations_completed"
    assert result["planned_count"] == 24
    assert result["completed_count"] == 24
    assert result["failed_count"] == 0
    assert len(result["conversations"]) == 24
    assert all(item["status"] == "completed" for item in result["conversations"])
    assert all(item["agent_source"] == "mock" for item in result["conversations"])

    saved = client.get(f"/api/v1/evaluation-tasks/{task['id']}/conversations")
    assert saved.status_code == 200
    assert len(saved.json()) == 24

    detail = client.get(f"/api/v1/conversations/{saved.json()[0]['id']}")
    assert detail.status_code == 200
    turns = detail.json()["turns"]
    assert len(turns) >= 3
    assert turns[0]["speaker"] == "agent"
    assert {turn["speaker"] for turn in turns} == {"agent", "user"}
    agent_turns = [turn["content"] for turn in turns if turn["speaker"] == "agent"]
    assert len(agent_turns) == len(set(agent_turns))


def test_debug_failure_marks_only_first_matching_conversation_failed_and_continues(client):
    task = prepare_confirmed_task(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")

    response = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={"fail_test_case_key": "TC08"},
    )

    assert response.status_code == 201
    result = response.json()
    assert result["task"]["status"] == "conversations_completed"
    assert result["planned_count"] == 24
    assert result["completed_count"] == 23
    assert result["failed_count"] == 1
    assert len(result["conversations"]) == 24

    failed = [item for item in result["conversations"] if item["status"] == "failed"]
    completed = [item for item in result["conversations"] if item["status"] == "completed"]
    assert len(failed) == 1
    assert len(completed) == 23
    assert failed[0]["test_case_key"] == "TC08"
    assert failed[0]["run_index"] == 1
    assert failed[0]["failure_reason"] == "MockAgentClient debug failure for TC08 run 1"


def test_test_case_generation_requires_confirmed_task_spec(client):
    task = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "未确认 TaskSpec",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    ).json()
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "TASK_SPEC_NOT_CONFIRMED"


@pytest.mark.parametrize(
    ("builtin_key", "test_case_key", "user_type", "user_message", "expected_phrase"),
    [
        (
            "delivery_contract_notice",
            "TC01",
            "正常流程覆盖型",
            "是我，您说。",
            "配送",
        ),
        (
            "delivery_contract_notice",
            "TC08",
            "高风险触发型",
            "你能保证一定有优惠或者特殊政策吗？",
            "平台规则",
        ),
        (
            "course_live_upgrade",
            "TC03",
            "忙碌 / 开车型",
            "我正在开车，不方便听。",
            "稍后",
        ),
    ],
)
def test_mock_agent_uses_business_like_local_templates(
    builtin_key,
    test_case_key,
    user_type,
    user_message,
    expected_phrase,
):
    from app.conversation_services import MockAgentClient

    test_case = SimpleNamespace(
        task=SimpleNamespace(builtin_key=builtin_key),
        test_case_key=test_case_key,
        user_type=user_type,
    )
    agent = MockAgentClient()

    opening = agent.opening(test_case)
    reply = agent.reply(test_case, user_message, user_turn_index=0)

    assert agent.source == "mock"
    assert opening.startswith("[mock] ")
    assert reply.startswith("[mock] ")
    assert expected_phrase in f"{opening}\n{reply}"
    assert "这里是本地规则演示" not in opening
    assert "已收到：" not in reply
    assert "我会按演示规则继续处理" not in reply


def test_mock_agent_normal_flow_uses_distinct_round_aware_replies():
    from app.conversation_services import MockAgentClient

    test_case = SimpleNamespace(
        task=SimpleNamespace(builtin_key="delivery_contract_notice"),
        test_case_key="TC01",
        user_type="正常流程覆盖型",
    )
    agent = MockAgentClient()

    replies = [
        agent.reply(test_case, "是我，您说。", user_turn_index=0),
        agent.reply(test_case, "可以，继续。", user_turn_index=1),
        agent.reply(test_case, "我了解了，谢谢。", user_turn_index=2),
    ]

    assert agent.source == "mock"
    assert all(reply.startswith("[mock] ") for reply in replies)
    assert len(replies) == len(set(replies))
    assert "是否方便开始配送" in replies[0]
    assert "完成对应单量要求" in replies[1]
    assert "感谢您的配合" in replies[2]
