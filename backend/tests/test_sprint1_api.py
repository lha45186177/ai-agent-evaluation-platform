import pytest


BUILTIN_KEYS = {
    "delivery_contract_notice",
    "course_live_upgrade",
}


def create_task(client, payload):
    response = client.post("/api/v1/evaluation-tasks", json=payload)
    assert response.status_code == 201
    return response.json()


def test_lists_the_two_sprint1_builtin_tasks(client):
    response = client.get("/api/v1/builtin-tasks")

    assert response.status_code == 200
    tasks = response.json()
    assert {task["key"] for task in tasks} == BUILTIN_KEYS


@pytest.mark.parametrize("builtin_key", sorted(BUILTIN_KEYS))
def test_builtin_task_generates_task_spec_and_criteria(client, builtin_key):
    task = create_task(
        client,
        {
            "name": f"{builtin_key} test",
            "source_type": "builtin",
            "builtin_key": builtin_key,
        },
    )

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    assert response.status_code == 201
    result = response.json()
    assert result["task"]["status"] == "criteria_generated"
    assert result["task_spec"]["task_id"] == task["id"]
    assert result["task_spec"]["status"] == "draft"
    assert result["task_spec"]["flow_nodes"]
    assert result["criteria"]
    assert {item["category"] for item in result["criteria"]} >= {
        "flow",
        "faq",
        "constraint",
        "risk",
    }

    saved_spec = client.get(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")
    saved_criteria = client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria")
    assert saved_spec.status_code == 200
    assert saved_criteria.status_code == 200
    assert {
        item["criterion_key"]: item for item in saved_criteria.json()
    } == {
        item["criterion_key"]: item for item in result["criteria"]
    }


def test_pasted_text_task_is_saved_and_short_instruction_needs_more_information(client):
    task = create_task(
        client,
        {
            "name": "文本任务",
            "source_type": "pasted_text",
            "raw_instruction": "通知用户服务即将升级，并确认用户是否了解变更。",
        },
    )

    assert task["status"] == "created"
    assert task["raw_instruction"] == "通知用户服务即将升级，并确认用户是否了解变更。"

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "NEED_MORE_TASK_INFORMATION"
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria").json() == []


def test_task_spec_can_be_confirmed(client):
    task = create_task(
        client,
        {
            "name": "骑手通知验收",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    )
    generated = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec").json()

    response = client.post(f"/api/v1/evaluation-tasks/{task['id']}/task-spec/confirm")

    assert response.status_code == 200
    confirmed = response.json()
    assert confirmed["id"] == generated["task_spec"]["id"]
    assert confirmed["status"] == "confirmed"
    assert confirmed["confirmed_at"] is not None


def test_rejects_missing_pasted_text_instruction(client):
    response = client.post(
        "/api/v1/evaluation-tasks",
        json={"name": "缺少文本", "source_type": "pasted_text"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RAW_INSTRUCTION_REQUIRED"
