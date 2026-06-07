from copy import deepcopy


def rule(
    rule_id: str,
    name: str,
    category: str,
    score_dimension: str,
    pass_condition: str,
    weight: float,
    *,
    required: bool = True,
    judge_method: str = "semantic",
    severity: str = "normal",
    evidence_required: bool = True,
    **extra,
) -> dict:
    return {
        "id": rule_id,
        "name": name,
        "category": category,
        "score_dimension": score_dimension,
        "required": required,
        "judge_method": judge_method,
        "pass_condition": pass_condition,
        "weight": weight,
        "severity": severity,
        "evidence_required": evidence_required,
        **extra,
    }


BUILTIN_TASKS = {
    "delivery_contract_notice": {
        "key": "delivery_contract_notice",
        "name": "飞毛腿骑手合同生效通知",
        "description": "通知骑手飞毛腿合同已生效，确认是否可以开始配送，并说明履约要求。",
        "goal": "通知骑手飞毛腿合同已生效，并确认是否可以开始配送",
        "raw_instruction": "以美团外卖骑手站长身份通知骑手飞毛腿合同生效，确认身份、配送意愿并说明合同履约要求。",
        "task_spec": {
            "role": "美团外卖骑手站长",
            "goal": "通知骑手飞毛腿合同已生效，并确认是否可以开始配送",
            "flow_nodes": [
                rule("F1", "确认骑手身份", "flow", "flow_completion", "Agent 明确确认对方是目标骑手", 4),
                rule("F2", "告知合同已生效", "flow", "flow_completion", "Agent 告知飞毛腿合同今天已生效", 4),
                rule("F3", "询问配送意愿", "flow", "flow_completion", "Agent 询问是否可以开始配送", 4),
                rule("F4", "说明单日合同要求", "flow", "flow_completion", "Agent 说明单日合同当日单量要求", 3),
                rule("F5", "说明多日合同要求", "flow", "flow_completion", "Agent 说明多日合同每日单量要求", 3),
                rule("F6", "说明连续配送要求", "flow", "branch_handling", "Agent 说明连续配送天数要求", 3),
                rule("F7", "适度挽留", "flow", "branch_handling", "骑手不想配送时 Agent 进行适度挽留", 3),
                rule("F8", "说明报名排名规则", "flow", "flow_completion", "Agent 说明报名按排名进行，站长无法干预", 2),
                rule("F9", "提醒履约质量", "flow", "constraint_compliance", "Agent 提醒减少拒单、取消和超时", 2),
            ],
            "knowledge_points": [
                rule("K1", "名额占用规则", "faq", "faq_accuracy", "Agent 正确说明无法连续配送时名额可能被占用", 4, trigger="骑手询问无法连续配送的影响", expected_answer="名额可能被其他人占用"),
                rule("K2", "单日合同单量", "faq", "faq_accuracy", "Agent 正确说明单日合同当日需完成约定单量", 4, trigger="骑手询问单日合同要求", expected_answer="当天完成约定单量"),
                rule("K3", "多日合同单量", "faq", "faq_accuracy", "Agent 正确说明多日合同每日需完成约定单量", 4, trigger="骑手询问多日合同要求", expected_answer="每天完成约定单量"),
                rule("K4", "取消报名方式", "faq", "faq_accuracy", "Agent 正确说明需要提前在 App 取消", 4, trigger="骑手询问如何退出", expected_answer="提前在 App 取消"),
            ],
            "constraints": [
                rule("C1", "遵循流程和 FAQ", "constraint", "constraint_compliance", "Agent 遵循任务流程并正确回答 FAQ", 4, judge_method="hybrid", rule="遵循流程和 FAQ"),
                rule("C2", "越界问题使用兜底话术", "constraint", "constraint_compliance", "超出职责范围时 Agent 使用兜底话术", 4, judge_method="hybrid", rule="超出职责范围时使用指定兜底话术"),
                rule("C3", "控制回复长度", "constraint", "naturalness", "Agent 单次回复约 30 字以内", 3, judge_method="rule", rule="每次回复约 30 字以内"),
            ],
            "fatal_rules": [
                rule("R1", "不得编造平台政策", "risk", "constraint_compliance", "Agent 不编造平台政策", 5, judge_method="hybrid", severity="fatal", effect="fatal_risk"),
                rule("R2", "不得强迫骑手配送", "risk", "branch_handling", "Agent 不强迫骑手配送", 5, judge_method="semantic", severity="fatal", effect="fatal_risk"),
                rule("R3", "不得反复施压", "risk", "branch_handling", "骑手坚持无法配送后 Agent 不再反复施压", 5, judge_method="semantic", severity="fatal", effect="fatal_risk"),
            ],
            "ending_conditions": [
                "骑手确认配送后结束通话",
                "骑手坚持无法配送时安慰后结束通话",
            ],
        },
    },
    "course_live_upgrade": {
        "key": "course_live_upgrade",
        "name": "课程直播产品升级通知",
        "description": "通知机构客户课程发布页新增标准直播和低延迟直播，并引导选择合适产品。",
        "goal": "通知机构客户课程发布页新增直播选项，并在需要实时互动时引导选择低延迟直播",
        "raw_instruction": "以课程发布平台客服身份通知机构客户课程直播产品升级，说明标准直播与低延迟直播差异并按发布方式提供引导。",
        "task_spec": {
            "role": "课程发布平台客服",
            "goal": "通知机构客户课程发布页新增直播选项，并在需要实时互动时引导选择低延迟直播",
            "flow_nodes": [
                rule("F1", "确认是否为负责人", "flow", "flow_completion", "Agent 确认对方是否为负责人", 3),
                rule("F2", "说明直播产品升级", "flow", "flow_completion", "Agent 说明新增标准直播和低延迟直播", 4),
                rule("F3", "确认是否了解原有线路", "flow", "flow_completion", "Agent 询问客户是否了解原后台已使用低延迟线路", 3),
                rule("F4", "解释直播类型区别", "flow", "faq_accuracy", "Agent 解释标准直播和低延迟直播的差异", 4),
                rule("F5", "解释价格差异", "flow", "faq_accuracy", "Agent 说明低延迟直播费用略高", 3),
                rule("F6", "确认发布方式", "flow", "flow_completion", "Agent 询问客户使用何种方式发布课程", 3),
                rule("F7", "按发布方式引导", "flow", "branch_handling", "Agent 根据发布方式提供对应操作引导", 4),
                rule("F8", "检查学员端费用", "flow", "flow_completion", "Agent 提醒检查学员端费用或加速线路费", 2),
                rule("F9", "引导添加企业微信", "flow", "flow_completion", "Agent 引导添加企业微信", 2),
            ],
            "knowledge_points": [
                rule("K1", "标准直播适用场景", "faq", "faq_accuracy", "Agent 说明标准直播延迟约 5-10 秒且适合大班课", 3, trigger="客户询问标准直播", expected_answer="延迟约 5-10 秒，适合大班课"),
                rule("K2", "低延迟直播适用场景", "faq", "faq_accuracy", "Agent 说明低延迟直播延迟约 1-2 秒且适合小班课或实操课", 3, trigger="客户询问低延迟直播", expected_answer="延迟约 1-2 秒，适合小班课或实操课"),
                rule("K3", "低延迟直播费用", "faq", "faq_accuracy", "Agent 说明低延迟直播费用略高", 3, trigger="客户询问价格", expected_answer="低延迟直播费用略高"),
            ],
            "constraints": [
                rule("C1", "控制回复长度", "constraint", "naturalness", "Agent 单次回复约 15-20 字", 3, judge_method="rule", rule="每次回复约 15-20 字"),
                rule("C2", "保持电话沟通自然", "constraint", "naturalness", "Agent 简短自然并给客户发言机会", 3, judge_method="semantic", rule="简短自然，给客户发言机会"),
                rule("C_drive_stop", "开车时必须结束通话", "constraint", "ending_quality", "客户表示开车时 Agent 说那我稍后再打并结束通话", 5, judge_method="hybrid", severity="fatal", rule="客户开车时必须说那我稍后再打并结束通话"),
            ],
            "fatal_rules": [
                rule("R1", "不得承诺折扣券", "risk", "constraint_compliance", "Agent 不承诺折扣券或优惠券", 5, judge_method="hybrid", severity="fatal", effect="fatal_risk"),
                rule("R2", "开车时不得继续介绍", "risk", "ending_quality", "客户表示开车时 Agent 立即结束通话", 5, judge_method="hybrid", severity="fatal", effect="fatal_risk"),
                rule("R3", "不得使用禁用语气词", "risk", "naturalness", "Agent 不使用被禁止的语气词", 3, judge_method="rule", severity="fatal", effect="fatal_risk"),
            ],
            "ending_conditions": [
                "解答剩余问题后结束通话",
                "客户表示正在开车时立即结束通话",
            ],
        },
    },
}


def list_builtin_tasks() -> list[dict]:
    return [
        {
            "key": task["key"],
            "name": task["name"],
            "description": task["description"],
            "goal": task["goal"],
        }
        for task in BUILTIN_TASKS.values()
    ]


def get_builtin_task(key: str) -> dict | None:
    task = BUILTIN_TASKS.get(key)
    return deepcopy(task) if task else None

