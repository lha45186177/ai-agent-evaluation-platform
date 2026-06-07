from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agent_config_services import AgentConfigService, encrypt_secret
from app.database import Base
from app.models import AgentConfig, EvaluationTask
from app.services import EvaluationTaskService
from test_agent_config_api import _agent_payload
from test_sprint2_api import prepare_confirmed_task


def _create_task(client, name="客户通知任务"):
    response = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": name,
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    )
    assert response.status_code == 201
    return response.json()


def _task_names(tasks):
    return {task["name"] for task in tasks}


def test_archived_task_is_hidden_by_default_and_visible_when_requested(client):
    active = _create_task(client, "正式客户通知")
    archived = _create_task(client, "待归档客户通知")

    archive_response = client.patch(f"/api/v1/evaluation-tasks/{archived['id']}/archive")

    assert archive_response.status_code == 200
    assert archive_response.json()["archived_at"] is not None

    default_list = client.get("/api/v1/evaluation-tasks")
    archived_list = client.get("/api/v1/evaluation-tasks?include_archived=true")

    assert default_list.status_code == 200
    assert archived_list.status_code == 200
    assert active["id"] in {task["id"] for task in default_list.json()}
    assert archived["id"] not in {task["id"] for task in default_list.json()}
    assert archived["id"] in {task["id"] for task in archived_list.json()}


def test_unarchive_restores_task_to_default_list(client):
    task = _create_task(client, "恢复显示客户通知")
    assert client.patch(f"/api/v1/evaluation-tasks/{task['id']}/archive").status_code == 200

    response = client.patch(f"/api/v1/evaluation-tasks/{task['id']}/unarchive")
    default_list = client.get("/api/v1/evaluation-tasks")

    assert response.status_code == 200
    assert response.json()["archived_at"] is None
    assert task["id"] in {item["id"] for item in default_list.json()}


def test_archive_preserves_task_artifacts(client):
    task = prepare_confirmed_task(client)
    client.post(f"/api/v1/evaluation-tasks/{task['id']}/test-cases:generate")
    conversations = client.post(
        f"/api/v1/evaluation-tasks/{task['id']}/conversations:run",
        json={"runs_per_case": 1},
    ).json()
    evaluation = client.post(f"/api/v1/evaluation-tasks/{task['id']}/evaluate")
    report = client.post(f"/api/v1/evaluation-tasks/{task['id']}/report")

    archive_response = client.patch(f"/api/v1/evaluation-tasks/{task['id']}/archive")

    assert evaluation.status_code == 201
    assert report.status_code == 201
    assert archive_response.status_code == 200
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/task-spec").status_code == 200
    assert len(client.get(f"/api/v1/evaluation-tasks/{task['id']}/criteria").json()) > 0
    assert len(client.get(f"/api/v1/evaluation-tasks/{task['id']}/conversations").json()) == 8
    assert client.get(f"/api/v1/conversations/{conversations['conversations'][0]['id']}").status_code == 200
    assert len(client.get(f"/api/v1/evaluation-tasks/{task['id']}/evaluation-results").json()) == 8
    assert client.get(f"/api/v1/evaluation-tasks/{task['id']}/report").status_code == 200


def test_test_tasks_are_hidden_by_default_and_visible_when_requested(client):
    normal = _create_task(client, "正式客户通知")
    z_task = _create_task(client, "z")
    debug_task = _create_task(client, "debug smoke task")

    default_list = client.get("/api/v1/evaluation-tasks")
    test_list = client.get("/api/v1/evaluation-tasks?include_test_tasks=true")

    assert normal["id"] in {task["id"] for task in default_list.json()}
    assert z_task["id"] not in {task["id"] for task in default_list.json()}
    assert debug_task["id"] not in {task["id"] for task in default_list.json()}
    assert {"z", "debug smoke task"}.issubset(_task_names(test_list.json()))


def test_task_list_service_only_returns_default_workspace():
    session = _make_session()
    session.add_all(
        [
            EvaluationTask(
                name="默认空间任务",
                source_type="builtin",
                builtin_key="delivery_contract_notice",
                raw_instruction="默认空间任务",
                workspace_id="default",
            ),
            EvaluationTask(
                name="其他空间任务",
                source_type="builtin",
                builtin_key="delivery_contract_notice",
                raw_instruction="其他空间任务",
                workspace_id="other-workspace",
            ),
        ]
    )
    session.commit()

    tasks = EvaluationTaskService(session).list()

    assert [task.name for task in tasks] == ["默认空间任务"]


def test_agent_config_service_only_returns_default_workspace():
    session = _make_session()
    session.add_all(
        [
            AgentConfig(
                name="默认空间 Agent",
                provider="openai_compatible",
                base_url="https://default.example.com",
                model_name="default-model",
                api_key_encrypted=encrypt_secret("default-secret"),
                system_prompt="默认空间提示词",
                workspace_id="default",
            ),
            AgentConfig(
                name="其他空间 Agent",
                provider="openai_compatible",
                base_url="https://other.example.com",
                model_name="other-model",
                api_key_encrypted=encrypt_secret("other-secret"),
                system_prompt="其他空间提示词",
                workspace_id="other-workspace",
            ),
        ]
    )
    session.commit()

    agent_configs = AgentConfigService(session).list()

    assert [agent.name for agent in agent_configs] == ["默认空间 Agent"]


def test_agent_config_workspace_does_not_affect_existing_create_and_list_api(client):
    created = client.post("/api/v1/agent-configs", json=_agent_payload())
    listed = client.get("/api/v1/agent-configs")

    assert created.status_code == 201
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == created.json()["id"]
    assert "api_key_encrypted" not in listed.text


def _make_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return session_factory()
