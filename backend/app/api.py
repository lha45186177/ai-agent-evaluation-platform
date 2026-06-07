import logging
from email.parser import BytesParser
from email.policy import default

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.builtin_tasks import list_builtin_tasks
from app.database import get_db
from app.agent_config_services import AgentConfigService
from app.conversation_services import ConversationRunner, ConversationService, TestCaseGenerator
from app.excel_import_services import ExcelTaskImportService
from app.model_clients import (
    SingleModelClient,
    ensure_model_configured,
    get_model_client_config,
    model_config_status,
    sanitize_model_error,
)
from app.schemas import (
    AgentConfigCreate,
    AgentConfigRead,
    AgentConfigTestRead,
    AgentConfigUpdate,
    BuiltinTaskSummary,
    CheckResultRead,
    ConversationRead,
    ConversationRunRead,
    ConversationRunRequest,
    EvaluationResultRead,
    EvaluationCriterionRead,
    EvaluationTaskCreate,
    EvaluationTaskRead,
    ExcelImportResultRead,
    EvaluationRunRead,
    EvidenceItemRead,
    GeneratedTaskSpecRead,
    GeneratedTestCasesRead,
    ModelConfigStatusRead,
    ModelConfigTestRead,
    ReportMarkdownRead,
    ReportRead,
    TaskSpecRead,
    TestCaseGenerateRequest,
    TestCaseRead,
)
from app.evaluation_services import EvaluationQueryService, EvaluationRunner
from app.errors import DomainError
from app.report_services import ReportService
from app.services import EvaluationTaskService, TaskSpecService

router = APIRouter(prefix="/api/v1")
logger = logging.getLogger(__name__)


@router.get("/builtin-tasks", response_model=list[BuiltinTaskSummary])
def get_builtin_tasks():
    return list_builtin_tasks()


@router.post(
    "/evaluation-tasks",
    response_model=EvaluationTaskRead,
    status_code=status.HTTP_201_CREATED,
)
def create_evaluation_task(payload: EvaluationTaskCreate, db: Session = Depends(get_db)):
    return EvaluationTaskService(db).create(payload)


@router.post(
    "/evaluation-tasks/import-excel",
    response_model=ExcelImportResultRead,
    status_code=status.HTTP_201_CREATED,
)
async def import_evaluation_tasks_from_excel(request: Request, db: Session = Depends(get_db)):
    filename, content = await _read_multipart_file(request)
    return ExcelTaskImportService(db).import_file(filename=filename, content=content)


@router.get("/evaluation-tasks", response_model=list[EvaluationTaskRead])
def get_evaluation_tasks(
    include_archived: bool = Query(default=False),
    include_test_tasks: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    return EvaluationTaskService(db).list(
        include_archived=include_archived,
        include_test_tasks=include_test_tasks,
    )


@router.get("/evaluation-tasks/{task_id}", response_model=EvaluationTaskRead)
def get_evaluation_task(task_id: str, db: Session = Depends(get_db)):
    return EvaluationTaskService(db).get(task_id)


@router.patch("/evaluation-tasks/{task_id}/archive", response_model=EvaluationTaskRead)
def archive_evaluation_task(task_id: str, db: Session = Depends(get_db)):
    return EvaluationTaskService(db).archive(task_id)


@router.patch("/evaluation-tasks/{task_id}/unarchive", response_model=EvaluationTaskRead)
def unarchive_evaluation_task(task_id: str, db: Session = Depends(get_db)):
    return EvaluationTaskService(db).unarchive(task_id)


@router.post(
    "/evaluation-tasks/{task_id}/task-spec",
    response_model=GeneratedTaskSpecRead,
    status_code=status.HTTP_201_CREATED,
)
def generate_task_spec(task_id: str, db: Session = Depends(get_db)):
    task, task_spec, criteria = TaskSpecService(db).generate(task_id)
    return {"task": task, "task_spec": task_spec, "criteria": criteria}


@router.get("/evaluation-tasks/{task_id}/task-spec", response_model=TaskSpecRead)
def get_task_spec(task_id: str, db: Session = Depends(get_db)):
    return TaskSpecService(db).get(task_id)


@router.post("/evaluation-tasks/{task_id}/task-spec/confirm", response_model=TaskSpecRead)
def confirm_task_spec(task_id: str, db: Session = Depends(get_db)):
    return TaskSpecService(db).confirm(task_id)


@router.get(
    "/evaluation-tasks/{task_id}/criteria",
    response_model=list[EvaluationCriterionRead],
)
def get_evaluation_criteria(task_id: str, db: Session = Depends(get_db)):
    return TaskSpecService(db).criteria(task_id)


@router.get("/model-config/status", response_model=ModelConfigStatusRead)
def get_model_config_status():
    return model_config_status()


@router.post("/model-config/test", response_model=ModelConfigTestRead)
def test_model_config():
    config = ensure_model_configured(get_model_client_config())
    try:
        SingleModelClient(config).test_connection()
    except Exception as error:
        safe_message = sanitize_model_error(str(error), config.api_key)
        logger.warning("Model connection test failed: %s", safe_message)
        raise DomainError(
            "MODEL_CONNECTION_TEST_FAILED",
            f"模型连接测试失败：{safe_message}",
            status_code=502,
        ) from error
    return {
        "configured": True,
        "success": True,
        "provider": config.provider,
        "model_name": config.model_name,
        "message": "模型连接测试成功",
    }


@router.post("/agent-configs", response_model=AgentConfigRead, status_code=status.HTTP_201_CREATED)
def create_agent_config(payload: AgentConfigCreate, db: Session = Depends(get_db)):
    return AgentConfigService(db).create(payload)


@router.get("/agent-configs", response_model=list[AgentConfigRead])
def get_agent_configs(include_archived: bool = False, db: Session = Depends(get_db)):
    return AgentConfigService(db).list(include_archived=include_archived)


@router.get("/agent-configs/{agent_id}", response_model=AgentConfigRead)
def get_agent_config(agent_id: str, db: Session = Depends(get_db)):
    return AgentConfigService(db).get(agent_id)


@router.patch("/agent-configs/{agent_id}", response_model=AgentConfigRead)
def update_agent_config(agent_id: str, payload: AgentConfigUpdate, db: Session = Depends(get_db)):
    return AgentConfigService(db).update(agent_id, payload)


@router.patch("/agent-configs/{agent_id}/archive", response_model=AgentConfigRead)
def archive_agent_config(agent_id: str, db: Session = Depends(get_db)):
    return AgentConfigService(db).archive(agent_id)


@router.patch("/agent-configs/{agent_id}/unarchive", response_model=AgentConfigRead)
def unarchive_agent_config(agent_id: str, db: Session = Depends(get_db)):
    return AgentConfigService(db).unarchive(agent_id)


@router.delete("/agent-configs/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_agent_config(agent_id: str, db: Session = Depends(get_db)):
    AgentConfigService(db).delete(agent_id)
    return None


@router.post("/agent-configs/{agent_id}/test", response_model=AgentConfigTestRead)
def test_agent_config(agent_id: str, db: Session = Depends(get_db)):
    config = AgentConfigService(db).to_model_client_config(agent_id)
    try:
        SingleModelClient(config).test_connection()
    except Exception as error:
        safe_message = sanitize_model_error(str(error), config.api_key)
        logger.warning("Agent connection test failed agent_id=%s reason=%s", agent_id, safe_message)
        raise DomainError(
            "AGENT_CONNECTION_TEST_FAILED",
            f"被测 Agent 连接测试失败：{safe_message}",
            status_code=502,
        ) from error
    return {
        "success": True,
        "provider": config.provider,
        "model_name": config.model_name or "",
        "message": "被测 Agent 连接测试成功",
    }


@router.post(
    "/evaluation-tasks/{task_id}/test-cases:generate",
    response_model=GeneratedTestCasesRead,
    status_code=status.HTTP_201_CREATED,
)
def generate_test_cases(
    task_id: str,
    payload: TestCaseGenerateRequest = TestCaseGenerateRequest(),
    db: Session = Depends(get_db),
):
    task, test_cases = TestCaseGenerator(db).generate(
        task_id,
        test_case_source=payload.test_case_source,
    )
    first = test_cases[0]
    return {
        "task": task,
        "generated_count": len(test_cases),
        "requested_test_case_source": payload.test_case_source,
        "effective_test_case_source": first.test_case_source,
        "fallback_reason": first.fallback_reason,
        "test_cases": test_cases,
    }


@router.get("/evaluation-tasks/{task_id}/test-cases", response_model=list[TestCaseRead])
def get_test_cases(task_id: str, db: Session = Depends(get_db)):
    return TestCaseGenerator(db).list(task_id)


@router.post(
    "/evaluation-tasks/{task_id}/conversations:run",
    response_model=ConversationRunRead,
    status_code=status.HTTP_201_CREATED,
)
def run_conversations(
    task_id: str,
    payload: ConversationRunRequest,
    db: Session = Depends(get_db),
):
    result = ConversationRunner(db).run(
        task_id,
        runs_per_case=payload.runs_per_case,
        fail_test_case_key=payload.fail_test_case_key,
        agent_source=payload.agent_source,
        user_simulator_source=payload.user_simulator_source,
        agent_config_id=payload.agent_config_id,
    )
    return {
        "task": result.task,
        "planned_count": result.planned_count,
        "completed_count": result.completed_count,
        "failed_count": result.failed_count,
        "conversations": result.conversations,
    }


@router.get(
    "/evaluation-tasks/{task_id}/conversations",
    response_model=list[ConversationRead],
)
def get_conversations(task_id: str, db: Session = Depends(get_db)):
    return ConversationService(db).list(task_id)


@router.get("/conversations/{conversation_id}", response_model=ConversationRead)
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    return ConversationService(db).get(conversation_id)


@router.post(
    "/evaluation-tasks/{task_id}/evaluate",
    response_model=EvaluationRunRead,
    status_code=status.HTTP_201_CREATED,
)
def evaluate_task(task_id: str, db: Session = Depends(get_db)):
    result = EvaluationRunner(db).run(task_id)
    return {
        "task": result.task,
        "evaluated_count": result.evaluated_count,
        "skipped_count": result.skipped_count,
        "evaluation_results": result.evaluation_results,
    }


@router.get(
    "/evaluation-tasks/{task_id}/evaluation-results",
    response_model=list[EvaluationResultRead],
)
def get_evaluation_results(task_id: str, db: Session = Depends(get_db)):
    return EvaluationQueryService(db).list_results(task_id)


@router.get(
    "/conversations/{conversation_id}/check-results",
    response_model=list[CheckResultRead],
)
def get_check_results(conversation_id: str, db: Session = Depends(get_db)):
    return EvaluationQueryService(db).list_check_results(conversation_id)


@router.get(
    "/conversations/{conversation_id}/evidence-items",
    response_model=list[EvidenceItemRead],
)
def get_evidence_items(conversation_id: str, db: Session = Depends(get_db)):
    return EvaluationQueryService(db).list_evidence_items(conversation_id)


@router.post(
    "/evaluation-tasks/{task_id}/report",
    response_model=ReportRead,
    status_code=status.HTTP_201_CREATED,
)
def generate_report(task_id: str, db: Session = Depends(get_db)):
    return ReportService(db).generate(task_id)


@router.get(
    "/evaluation-tasks/{task_id}/report",
    response_model=ReportRead,
)
def get_report(task_id: str, db: Session = Depends(get_db)):
    return ReportService(db).get_latest(task_id)


@router.get(
    "/evaluation-tasks/{task_id}/report/markdown",
    response_model=ReportMarkdownRead,
)
def get_report_markdown(task_id: str, db: Session = Depends(get_db)):
    return ReportService(db).get_markdown(task_id)


async def _read_multipart_file(request: Request) -> tuple[str, bytes]:
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" not in content_type:
        raise DomainError(
            "EXCEL_FILE_REQUIRED",
            "请上传 .xlsx 格式的 Excel 文件。",
            status_code=422,
        )
    body = await request.body()
    message = BytesParser(policy=default).parsebytes(
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8") + body
    )
    for part in message.iter_parts():
        if part.get_param("name", header="content-disposition") != "file":
            continue
        filename = part.get_filename() or ""
        content = part.get_payload(decode=True) or b""
        return filename, content
    raise DomainError(
        "EXCEL_FILE_REQUIRED",
        "请上传 .xlsx 格式的 Excel 文件。",
        status_code=422,
    )
