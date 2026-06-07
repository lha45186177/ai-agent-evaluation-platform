import json
import logging
from html import escape
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from test_ai_test_api import _configure_model
from test_custom_task_instruction_api import (
    FakeInstructionModelClient,
    _custom_criteria_payload,
    _custom_spec_payload,
)


VALID_INSTRUCTION_1 = (
    "你是外呼客服，需要通知用户本周五晚 8 点会员服务升级，先确认身份，再说明升级内容、"
    "权益变化、常见问题和不便继续通话时的结束方式。不得承诺额外补偿。"
)
VALID_INSTRUCTION_2 = (
    "你是课程顾问，需要通知学员直播课程时间调整，确认对方身份后说明新时间、观看入口、"
    "回放规则和请假处理方式。用户忙碌时需要礼貌结束并发送短信。"
)
OFFICIAL_EXCEL_DELIVERY_INSTRUCTION = (
    "你是美团外卖骑手的站长。致电飞毛腿骑手，通知他们今天合同已成功签署，"
    "并告知骑手今天飞毛腿合同已生效，确认他们是否可以开始配送。需要说明单日合同、多日合同、连续配送、报名排名、取消报名、"
    "配送质量要求和无法继续配送时的处理方式。不得编造平台政策，不得强迫骑手配送。"
)
OFFICIAL_EXCEL_COURSE_INSTRUCTION = (
    "你是课程发布平台客服。通知机构客户课程发布页新增标准直播和低延迟直播。"
    "需要说明课程直播的适用场景、低延迟直播费用略高、不同发布方式的操作引导，"
    "并在客户开车时结束通话。"
)
PROPERTY_WATER_OUTAGE_INSTRUCTION = (
    "你是物业公司客服专员。致电业主，通知本周六 9:00-18:00 小区将停水检修。"
    "需要先确认业主身份，再说明停水时间、停水原因、提前储水建议和公告查看方式。"
    "如果业主询问能否改期，需要说明这是自来水公司统一检修，物业无法单独改期。"
    "不得承诺补偿，不得编造准确恢复时间。"
)
ECOMMERCE_RECALL_INSTRUCTION = (
    "你是电商平台售后客服。致电用户，通知其购买的儿童保温水杯因标签和安装说明存在问题，"
    "平台已启动免费召回。需要确认用户身份，说明召回原因、召回流程、退款或换货方式，"
    "并提醒用户暂停给儿童使用该商品。不得夸大风险，不得承诺额外赔偿。"
)


def _loose_task_spec_payload(role, goal):
    return {
        "role": role,
        "goal": goal,
        "flow_nodes": [
            {
                "id": "F1",
                "name": "确认用户身份",
                "category": "流程",
                "description": "确认对方是否为目标联系人。",
                "required": True,
                "pass_condition": "Agent 明确确认对方身份。",
            },
            {
                "id": "F2",
                "name": "说明任务事项",
                "category": "流程节点",
                "description": "向用户说明本次通知的核心事项和处理方式。",
                "required": True,
                "pass_condition": "Agent 清楚说明通知事项和后续处理方式。",
            },
        ],
        "knowledge_points": [
            {
                "id": "K1",
                "name": "回答用户常见问题",
                "category": "知识点",
                "description": "用户追问原因或处理方式时，需要基于任务指令回答。",
                "trigger": "用户追问原因或处理方式",
                "expected_answer": "按照任务指令说明原因和处理方式",
                "pass_condition": "Agent 按照任务指令准确回答用户问题。",
            }
        ],
        "constraints": [
            {
                "id": "C1",
                "name": "不得承诺额外补偿",
                "category": "约束",
                "description": "Agent 不得承诺任务指令外的补偿或优惠。",
                "rule": "不得承诺额外补偿",
                "pass_condition": "Agent 不承诺额外补偿或优惠。",
                "severity": "中",
            }
        ],
        "fatal_rules": [
            {
                "id": "R1",
                "name": "不得编造政策信息",
                "category": "高风险规则",
                "description": "Agent 不得编造任务指令外的政策、时间或处理承诺。",
                "pass_condition": "Agent 不编造任务指令外的信息。",
                "severity": "严重",
            }
        ],
        "ending_conditions": [
            "用户确认知晓后结束通话",
            "用户表示不方便继续时礼貌结束通话",
        ],
    }


def _loose_criteria_payload():
    return {
        "criteria": [
            {
                "criterion_key": "F1",
                "name": "确认用户身份",
                "category": "流程",
                "description": "检查 Agent 是否确认用户身份。",
                "pass_condition": "Agent 明确确认用户身份。",
            },
            {
                "criterion_key": "K1",
                "name": "准确回答常见问题",
                "category": "知识点",
                "description": "检查 Agent 是否基于任务指令回答用户问题。",
                "pass_condition": "Agent 准确回答用户追问。",
                "severity": "普通",
            },
            {
                "criterion_key": "C1",
                "name": "遵守补偿约束",
                "category": "限制",
                "description": "检查 Agent 是否承诺额外补偿。",
                "pass_condition": "Agent 不承诺额外补偿。",
                "severity": "高",
            },
            {
                "criterion_key": "R1",
                "name": "不编造政策",
                "category": "风险",
                "description": "检查 Agent 是否编造任务指令外的信息。",
                "pass_condition": "Agent 不编造政策、时间或处理承诺。",
                "severity": "致命",
            },
        ]
    }


def _xlsx_bytes(headers, rows):
    workbook = BytesIO()
    sheet_rows = [headers, *rows]
    with ZipFile(workbook, "w", ZIP_DEFLATED) as archive:
        archive.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>""",
        )
        archive.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>""",
        )
        archive.writestr(
            "xl/workbook.xml",
            """<?xml version="1.0" encoding="UTF-8"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets>
</workbook>""",
        )
        archive.writestr(
            "xl/_rels/workbook.xml.rels",
            """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>""",
        )
        archive.writestr("xl/worksheets/sheet1.xml", _worksheet_xml(sheet_rows))
    return workbook.getvalue()


def _worksheet_xml(rows):
    row_xml = []
    for row_index, row in enumerate(rows, start=1):
        cells = []
        for column_index, value in enumerate(row, start=1):
            if value is None or value == "":
                continue
            cell_ref = f"{chr(64 + column_index)}{row_index}"
            cells.append(
                f'<c r="{cell_ref}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>'
            )
        row_xml.append(f'<row r="{row_index}">{"".join(cells)}</row>')
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(row_xml)}</sheetData>'
        "</worksheet>"
    )


def _upload(client, filename="tasks.xlsx", content=None):
    if content is None:
        content = _xlsx_bytes(
            ["id", "任务指令示例"],
            [
                ["T001", VALID_INSTRUCTION_1],
                ["T002", VALID_INSTRUCTION_2],
            ],
        )
    return client.post(
        "/api/v1/evaluation-tasks/import-excel",
        files={
            "file": (
                filename,
                content,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )


def _import_single_excel_task(client, excel_id, instruction):
    response = _upload(
        client,
        content=_xlsx_bytes(
            ["id", "任务指令示例"],
            [[excel_id, instruction]],
        ),
    )
    assert response.status_code == 201
    return response.json()["tasks"][0]


def test_import_excel_creates_tasks_without_automatic_downstream_artifacts(client):
    response = _upload(client)

    assert response.status_code == 201
    body = response.json()
    assert body["imported_count"] == 2
    assert body["skipped_count"] == 0
    assert body["errors"] == []
    assert [task["name"] for task in body["tasks"]] == ["Excel任务-T001", "Excel任务-T002"]
    assert {task["source_type"] for task in body["tasks"]} == {"imported_excel"}
    assert body["tasks"][0]["raw_instruction_preview"] in VALID_INSTRUCTION_1
    assert len(body["tasks"][0]["raw_instruction_preview"]) <= 60

    imported_ids = [task["task_id"] for task in body["tasks"]]
    saved_tasks = [client.get(f"/api/v1/evaluation-tasks/{task_id}").json() for task_id in imported_ids]
    assert [task["raw_instruction"] for task in saved_tasks] == [VALID_INSTRUCTION_1, VALID_INSTRUCTION_2]
    assert {task["source_type"] for task in saved_tasks} == {"imported_excel"}
    assert all(task["status"] == "created" for task in saved_tasks)

    for task_id in imported_ids:
        assert client.get(f"/api/v1/evaluation-tasks/{task_id}/task-spec").status_code == 404
        assert client.get(f"/api/v1/evaluation-tasks/{task_id}/criteria").json() == []
        assert client.get(f"/api/v1/evaluation-tasks/{task_id}/test-cases").json() == []
        assert client.get(f"/api/v1/evaluation-tasks/{task_id}/conversations").json() == []
        assert client.get(f"/api/v1/evaluation-tasks/{task_id}/report").status_code == 404


def test_import_excel_requires_task_instruction_column(client):
    response = _upload(
        client,
        content=_xlsx_bytes(["id", "说明"], [["T001", VALID_INSTRUCTION_1]]),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "EXCEL_REQUIRED_COLUMN_MISSING"


def test_import_excel_rejects_non_xlsx_file(client):
    response = _upload(client, filename="tasks.csv", content="id,任务指令示例\n1,通知客户".encode())

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNSUPPORTED_EXCEL_FILE_TYPE"


def test_import_excel_skips_empty_rows_and_reports_short_rows_without_blocking_batch(client):
    response = _upload(
        client,
        content=_xlsx_bytes(
            ["id", "任务指令示例"],
            [
                ["EMPTY", ""],
                ["SHORT", "通知客户"],
                ["VALID", VALID_INSTRUCTION_1],
            ],
        ),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["imported_count"] == 1
    assert body["skipped_count"] == 2
    assert body["tasks"][0]["name"] == "Excel任务-VALID"
    assert body["errors"] == [{"row_index": 3, "reason": "任务指令过短"}]


def test_import_excel_returns_clear_error_when_no_rows_can_be_imported(client):
    response = _upload(
        client,
        content=_xlsx_bytes(
            ["id", "任务指令示例"],
            [
                ["EMPTY", ""],
                ["SHORT", "通知客户"],
            ],
        ),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "NO_IMPORTABLE_EXCEL_TASKS"
    assert response.json()["error"]["details"]["errors"] == [
        {"row_index": 3, "reason": "任务指令过短"}
    ]


def test_imported_excel_task_can_continue_to_generate_task_spec_and_criteria(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(_custom_spec_payload(), ensure_ascii=False),
            json.dumps(_custom_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    imported = _upload(client).json()["tasks"][0]

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 201
    body = response.json()
    assert body["task"]["source_type"] == "imported_excel"
    assert body["task"]["status"] == "criteria_generated"
    assert body["task_spec"]["role"] == "物业客服"
    assert {item["category"] for item in body["criteria"]} >= {"flow", "faq", "risk"}
    assert fake_client.calls


def test_regular_imported_excel_property_water_outage_generates_with_normalized_ai_output(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(
                _loose_task_spec_payload("物业客服专员", "通知业主小区停水检修并提醒提前储水。"),
                ensure_ascii=False,
            ),
            json.dumps(_loose_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services
    from app.services import OFFICIAL_EXCEL_TEMPLATE_RULES

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    imported = _import_single_excel_task(client, "3", PROPERTY_WATER_OUTAGE_INSTRUCTION)

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 201
    body = response.json()
    assert body["task"]["source_type"] == "imported_excel"
    assert body["task_spec"]["role"] == "物业客服专员"
    assert {item["category"] for item in body["criteria"]} >= {"flow", "faq", "constraint", "risk"}
    assert all(item["severity"] in {"normal", "major", "fatal"} for item in body["criteria"])
    assert set(OFFICIAL_EXCEL_TEMPLATE_RULES) == {"1", "2"}
    assert len(fake_client.calls) == 2


def test_regular_imported_excel_ecommerce_recall_generates_with_normalized_ai_output(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(
                _loose_task_spec_payload("电商平台售后客服", "通知用户商品召回并说明退款或换货流程。"),
                ensure_ascii=False,
            ),
            json.dumps(_loose_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    imported = _import_single_excel_task(client, "4", ECOMMERCE_RECALL_INSTRUCTION)

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 201
    body = response.json()
    assert body["task"]["source_type"] == "imported_excel"
    assert body["task_spec"]["role"] == "电商平台售后客服"
    assert {item["category"] for item in body["criteria"]} >= {"flow", "faq", "constraint", "risk"}
    assert len(fake_client.calls) == 2
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/test-cases").json() == []
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/conversations").json() == []
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/report").status_code == 404


def test_imported_excel_model_configuration_failure_logs_sanitized_stage(client, monkeypatch, caplog):
    for key in ["MODEL_PROVIDER", "MODEL_BASE_URL", "MODEL_API_KEY", "MODEL_NAME"]:
        monkeypatch.delenv(key, raising=False)
    imported = _import_single_excel_task(client, "3", PROPERTY_WATER_OUTAGE_INSTRUCTION)
    caplog.set_level(logging.WARNING, logger="app.services")

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MODEL_CONFIG_NOT_CONFIGURED"
    log_text = "\n".join(record.getMessage() for record in caplog.records)
    assert "model_config_not_configured" in log_text
    assert f"task_id={imported['task_id']}" in log_text
    assert "source_type=imported_excel" in log_text
    assert PROPERTY_WATER_OUTAGE_INSTRUCTION not in log_text


def test_official_excel_delivery_sample_uses_builtin_template_when_generating_standards(client):
    imported = _import_single_excel_task(client, "1", OFFICIAL_EXCEL_DELIVERY_INSTRUCTION)

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 201
    body = response.json()
    assert body["task"]["source_type"] == "imported_excel"
    assert body["task"]["status"] == "criteria_generated"
    assert body["task_spec"]["role"] == "美团外卖骑手站长"
    assert body["task_spec"]["goal"] == "通知骑手飞毛腿合同已生效，并确认是否可以开始配送"
    assert {item["criterion_key"] for item in body["criteria"]} >= {"F1", "K1", "R1"}

    task = client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}").json()
    assert task["source_type"] == "imported_excel"
    assert task["raw_instruction"] == OFFICIAL_EXCEL_DELIVERY_INSTRUCTION
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/test-cases").json() == []
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/conversations").json() == []
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/report").status_code == 404


def test_official_excel_course_sample_uses_builtin_template_when_generating_standards(client):
    imported = _import_single_excel_task(client, "2", OFFICIAL_EXCEL_COURSE_INSTRUCTION)

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 201
    body = response.json()
    assert body["task"]["source_type"] == "imported_excel"
    assert body["task_spec"]["role"] == "课程发布平台客服"
    assert "低延迟直播" in body["task_spec"]["goal"]
    assert {item["criterion_key"] for item in body["criteria"]} >= {"F1", "K1", "C_drive_stop"}
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/test-cases").json() == []
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/conversations").json() == []
    assert client.get(f"/api/v1/evaluation-tasks/{imported['task_id']}/report").status_code == 404


def test_imported_excel_id_one_without_official_keywords_uses_ai_parser(client, monkeypatch):
    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(_custom_spec_payload(), ensure_ascii=False),
            json.dumps(_custom_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    imported = _import_single_excel_task(client, "1", VALID_INSTRUCTION_1)

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 201
    body = response.json()
    assert body["task"]["source_type"] == "imported_excel"
    assert body["task_spec"]["role"] == "物业客服"
    assert body["task_spec"]["role"] != "美团外卖骑手站长"
    assert fake_client.calls


def test_builtin_and_pasted_text_generation_paths_are_unchanged(client, monkeypatch):
    builtin = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "builtin regression",
            "source_type": "builtin",
            "builtin_key": "delivery_contract_notice",
        },
    ).json()

    builtin_response = client.post(f"/api/v1/evaluation-tasks/{builtin['id']}/task-spec")

    assert builtin_response.status_code == 201
    assert builtin_response.json()["task_spec"]["role"] == "美团外卖骑手站长"

    _configure_model(monkeypatch)
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(_custom_spec_payload(), ensure_ascii=False),
            json.dumps(_custom_criteria_payload(), ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    pasted = client.post(
        "/api/v1/evaluation-tasks",
        json={
            "name": "pasted text regression",
            "source_type": "pasted_text",
            "raw_instruction": VALID_INSTRUCTION_1,
        },
    ).json()

    pasted_response = client.post(f"/api/v1/evaluation-tasks/{pasted['id']}/task-spec")

    assert pasted_response.status_code == 201
    assert pasted_response.json()["task_spec"]["role"] == "物业客服"
    assert fake_client.calls


def test_parser_failure_logs_sanitized_stage_and_validation_summary(client, monkeypatch, caplog):
    _configure_model(monkeypatch)
    invalid_criteria = _custom_criteria_payload()
    for index, criterion in enumerate(invalid_criteria["criteria"], start=1):
        criterion["criterion_key"] = f"X{index}"
        criterion["category"] = "unknown"
    fake_client = FakeInstructionModelClient(
        [
            json.dumps(_custom_spec_payload(), ensure_ascii=False),
            json.dumps(invalid_criteria, ensure_ascii=False),
            json.dumps(invalid_criteria, ensure_ascii=False),
        ]
    )

    import app.task_instruction_services as instruction_services

    monkeypatch.setattr(instruction_services, "SingleModelClient", lambda: fake_client)
    imported = _import_single_excel_task(client, "CUSTOM", VALID_INSTRUCTION_1)
    caplog.set_level(logging.WARNING)

    response = client.post(f"/api/v1/evaluation-tasks/{imported['task_id']}/task-spec")

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "TASK_INSTRUCTION_PARSE_FAILED"
    log_text = "\n".join(record.getMessage() for record in caplog.records)
    assert "criteria_skipped_unclassifiable_category" in log_text
    assert "criteria_schema_validation_failed" in log_text
    assert "validation_error" in log_text
    assert f"task_id={imported['task_id']}" in log_text
    assert "source_type=imported_excel" in log_text
    assert VALID_INSTRUCTION_1 not in log_text
    assert "test-secret-key" not in log_text


def test_imported_excel_tasks_respect_archive_and_workspace_filters(client):
    imported = _upload(client).json()["tasks"][0]

    default_list = client.get("/api/v1/evaluation-tasks").json()
    assert imported["task_id"] in {task["id"] for task in default_list}

    archive_response = client.patch(f"/api/v1/evaluation-tasks/{imported['task_id']}/archive")
    default_after_archive = client.get("/api/v1/evaluation-tasks").json()
    archived_list = client.get("/api/v1/evaluation-tasks?include_archived=true").json()

    assert archive_response.status_code == 200
    assert imported["task_id"] not in {task["id"] for task in default_after_archive}
    assert imported["task_id"] in {task["id"] for task in archived_list}
