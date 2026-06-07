from dataclasses import dataclass
from io import BytesIO
import re
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from sqlalchemy.orm import Session

from app.errors import DomainError
from app.models import EvaluationTask
from app.services import DEFAULT_WORKSPACE_ID

REQUIRED_INSTRUCTION_COLUMN = "任务指令示例"
OPTIONAL_ID_COLUMN = "id"
IMPORTED_EXCEL_SOURCE_TYPE = "imported_excel"
_MIN_IMPORT_INSTRUCTION_LENGTH = 30
_PREVIEW_LENGTH = 60


@dataclass
class ImportedExcelTask:
    task_id: str
    name: str
    source_type: str
    raw_instruction_preview: str


@dataclass
class ExcelImportRowError:
    row_index: int
    reason: str


@dataclass
class ExcelImportResult:
    imported_count: int
    skipped_count: int
    tasks: list[ImportedExcelTask]
    errors: list[ExcelImportRowError]


class ExcelTaskImportService:
    def __init__(self, db: Session):
        self.db = db

    def import_file(self, *, filename: str, content: bytes) -> ExcelImportResult:
        if not filename.lower().endswith(".xlsx"):
            raise DomainError(
                "UNSUPPORTED_EXCEL_FILE_TYPE",
                "请上传 .xlsx 格式的 Excel 文件。",
                status_code=422,
            )

        worksheet = self._load_active_sheet(content)
        header = [_cell_text(value) for value in next(worksheet.iter_rows(min_row=1, max_row=1, values_only=True), [])]
        try:
            instruction_index = header.index(REQUIRED_INSTRUCTION_COLUMN)
        except ValueError as error:
            raise DomainError(
                "EXCEL_REQUIRED_COLUMN_MISSING",
                "Excel 中缺少‘任务指令示例’列。",
                status_code=422,
            ) from error
        id_index = header.index(OPTIONAL_ID_COLUMN) if OPTIONAL_ID_COLUMN in header else None

        tasks: list[EvaluationTask] = []
        errors: list[ExcelImportRowError] = []
        skipped_count = 0
        for row_index, row in enumerate(worksheet.iter_rows(min_row=2, values_only=True), start=2):
            instruction = _cell_text(_row_value(row, instruction_index))
            if not instruction:
                skipped_count += 1
                continue
            if _too_short(instruction):
                skipped_count += 1
                errors.append(ExcelImportRowError(row_index=row_index, reason="任务指令过短"))
                continue
            excel_id = _cell_text(_row_value(row, id_index)) if id_index is not None else ""
            tasks.append(
                EvaluationTask(
                    name=_task_name(excel_id, instruction),
                    source_type=IMPORTED_EXCEL_SOURCE_TYPE,
                    builtin_key=None,
                    raw_instruction=instruction,
                    workspace_id=DEFAULT_WORKSPACE_ID,
                    status="created",
                )
            )

        if not tasks:
            raise DomainError(
                "NO_IMPORTABLE_EXCEL_TASKS",
                "未找到可导入的任务指令，请检查表格内容。",
                status_code=422,
                details={"errors": [_row_error_dict(error) for error in errors]},
            )

        self.db.add_all(tasks)
        self.db.commit()
        for task in tasks:
            self.db.refresh(task)

        return ExcelImportResult(
            imported_count=len(tasks),
            skipped_count=skipped_count,
            tasks=[
                ImportedExcelTask(
                    task_id=task.id,
                    name=task.name,
                    source_type=task.source_type,
                    raw_instruction_preview=_preview(task.raw_instruction),
                )
                for task in tasks
            ],
            errors=errors,
        )

    def _load_active_sheet(self, content: bytes):
        try:
            workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
        except (BadZipFile, InvalidFileException, ValueError) as error:
            raise DomainError(
                "UNSUPPORTED_EXCEL_FILE_TYPE",
                "请上传 .xlsx 格式的 Excel 文件。",
                status_code=422,
            ) from error
        return workbook.active


def _row_value(row: tuple, index: int | None):
    if index is None or index >= len(row):
        return None
    return row[index]


def _cell_text(value) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        return text[:-2]
    return text


def _too_short(raw_instruction: str) -> bool:
    compact = re.sub(r"\s+", "", raw_instruction)
    return len(compact) < _MIN_IMPORT_INSTRUCTION_LENGTH


def _task_name(excel_id: str, instruction: str) -> str:
    if excel_id:
        return f"Excel任务-{excel_id}"
    return f"Excel任务-{_preview(instruction, length=20)}"


def _preview(instruction: str, *, length: int = _PREVIEW_LENGTH) -> str:
    return instruction.strip()[:length]


def _row_error_dict(error: ExcelImportRowError) -> dict:
    return {"row_index": error.row_index, "reason": error.reason}
