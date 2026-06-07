from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.errors import DomainError
from app.models import (
    CheckResult,
    Conversation,
    EvaluationResult,
    EvaluationTask,
    EvidenceItem,
    Report,
    TaskSpec,
    utc_now,
)
from app.services import EvaluationTaskService


REPORT_JSON_KEYS = [
    "task_info",
    "overall_score",
    "dimension_scores",
    "risk_level",
    "fatal_summary",
    "task_completion_summary",
    "key_failed_nodes",
    "evidence_items",
    "deduction_reasons",
    "user_type_breakdown",
    "optimization_suggestions",
]


@dataclass
class GeneratedReportContent:
    report_json: dict
    markdown_content: str


def _round_score(value: float) -> float:
    return round(value, 2)


def _risk_level(results: list[EvaluationResult]) -> str:
    if any(result.risk_level == "fatal_risk" for result in results):
        return "fatal_risk"
    if any(result.risk_level == "major_risk" for result in results):
        return "major_risk"
    return "normal"


SOURCE_TYPE_LABELS = {
    "builtin": "示例任务",
    "pasted_text": "自定义任务指令",
    "imported_excel": "Excel 导入",
}

RISK_LEVEL_LABELS = {
    "normal": "正常",
    "major_risk": "主要风险",
    "fatal_risk": "严重风险",
}

DIMENSION_LABELS = {
    "branch_handling": "分支处理",
    "constraint_compliance": "约束遵循",
    "faq_accuracy": "FAQ 回答准确性",
    "flow_completion": "流程完成度",
    "naturalness": "对话自然度",
    "ending_quality": "结束方式合理性",
}


def _source_type_label(value: str | None) -> str:
    return SOURCE_TYPE_LABELS.get(value or "", value or "-")


def _risk_level_label(value: str | None) -> str:
    return RISK_LEVEL_LABELS.get(value or "", value or "-")


def _dimension_label(value: str) -> str:
    return DIMENSION_LABELS.get(value, value)


class MarkdownReportGenerator:
    def generate(
        self,
        task: EvaluationTask,
        task_spec: TaskSpec | None,
        evaluation_results: list[EvaluationResult],
        check_results: list[CheckResult],
        evidence_items: list[EvidenceItem],
    ) -> GeneratedReportContent:
        report_json = self._build_report_json(
            task,
            task_spec,
            evaluation_results,
            check_results,
            evidence_items,
        )
        return GeneratedReportContent(
            report_json=report_json,
            markdown_content=self._to_markdown(report_json),
        )

    def _build_report_json(
        self,
        task: EvaluationTask,
        task_spec: TaskSpec | None,
        evaluation_results: list[EvaluationResult],
        check_results: list[CheckResult],
        evidence_items: list[EvidenceItem],
    ) -> dict:
        if not evaluation_results:
            raise ValueError("缺少 EvaluationResult，无法生成报告")

        visible_deductions = [
            item for item in check_results
            if item.visibility == "user_visible"
            and item.diagnostic_code != "evidence_missing"
            and item.score_delta < 0
        ]
        evidence_by_check = {item.check_result_id: item for item in evidence_items}
        evidence_backed_deductions = [
            item for item in visible_deductions
            if item.id in evidence_by_check
        ]

        overall_score = self._overall_score(evidence_backed_deductions)
        dimension_scores = self._dimension_scores(evaluation_results, evidence_backed_deductions)
        risk_level = _risk_level(evaluation_results)
        fatal_summary = self._fatal_summary(risk_level, evidence_backed_deductions, overall_score)
        user_type_breakdown = self._user_type_breakdown(evaluation_results, evidence_backed_deductions)
        key_failed_nodes = self._key_failed_nodes(evidence_backed_deductions, evidence_by_check)
        report_evidence_items = [
            self._evidence_json(item)
            for item in evidence_items
            if item.check_result_id in {check.id for check in evidence_backed_deductions}
        ]
        deduction_reasons = sorted({item.reason for item in evidence_backed_deductions})

        report_json = {
            "task_info": {
                "task_id": task.id,
                "task_name": task.name,
                "source_type": task.source_type,
                "builtin_key": task.builtin_key,
                "role": task_spec.role if task_spec else None,
                "goal": task_spec.goal if task_spec else None,
            },
            "overall_score": overall_score,
            "dimension_scores": dimension_scores,
            "risk_level": risk_level,
            "fatal_summary": fatal_summary,
            "task_completion_summary": self._task_completion_summary(evaluation_results),
            "key_failed_nodes": key_failed_nodes,
            "evidence_items": report_evidence_items,
            "deduction_reasons": deduction_reasons,
            "user_type_breakdown": user_type_breakdown,
            "optimization_suggestions": self._optimization_suggestions(key_failed_nodes),
        }
        return {key: report_json[key] for key in REPORT_JSON_KEYS}

    def _overall_score(self, deductions: list[CheckResult]) -> float:
        visible_delta = sum(item.score_delta for item in deductions)
        return max(0.0, _round_score(100.0 + visible_delta))

    def _dimension_scores(
        self,
        evaluation_results: list[EvaluationResult],
        deductions: list[CheckResult],
    ) -> dict[str, float]:
        dimensions = sorted(
            {
                dimension
                for result in evaluation_results
                for dimension in result.dimension_scores
            } | {item.criterion.score_dimension for item in deductions}
        )
        return {
            dimension: max(
                0.0,
                _round_score(
                    100.0
                    + sum(
                        item.score_delta
                        for item in deductions
                        if item.criterion.score_dimension == dimension
                    )
                ),
            )
            for dimension in dimensions
        }

    def _fatal_summary(
        self,
        risk_level: str,
        deductions: list[CheckResult],
        overall_score: float,
    ) -> str:
        fatal_deductions = [
            item for item in deductions
            if item.severity == "fatal" and item.triggered and not item.passed
        ]
        if not fatal_deductions:
            return "未发现用户可见严重风险。"
        names = "、".join(sorted({item.criterion_name for item in fatal_deductions}))
        if overall_score >= 80:
            explanation = "说明：虽然整体得分较高，但命中严重风险规则。严重风险优先级高于总分，表示该 Agent 不应直接用于正式场景，不能只依据总分判断可用性。"
        else:
            explanation = "说明：当前总体评分较低，且命中严重风险规则。严重风险优先级高于总分，表示该 Agent 不应直接用于正式场景，不能只依据总分判断可用性。"
        if risk_level == "fatal_risk":
            return f"检测到严重风险：{names}。该风险需优先修复。\n\n{explanation}"
        return f"检测到高严重度风险：{names}。\n\n{explanation}"

    def _task_completion_summary(self, evaluation_results: list[EvaluationResult]) -> dict:
        completed = sum(1 for item in evaluation_results if item.task_completed)
        total = len(evaluation_results)
        return {
            "completed_conversations": completed,
            "total_conversations": total,
            "completion_rate": _round_score(completed / total * 100) if total else 0,
            "summary": f"{completed}/{total} 段有效对话完成任务目标。",
        }

    def _key_failed_nodes(
        self,
        deductions: list[CheckResult],
        evidence_by_check: dict[str, EvidenceItem],
    ) -> list[dict]:
        rows = []
        for result in sorted(
            deductions,
            key=lambda item: (item.severity != "fatal", item.score_delta, item.created_at),
        ):
            evidence = evidence_by_check[result.id]
            rows.append(
                {
                    "criterion_id": result.criterion_id,
                    "criterion_key": result.criterion_key,
                    "criterion_name": result.criterion_name,
                    "category": result.category,
                    "severity": result.severity,
                    "score_delta": result.score_delta,
                    "reason": result.reason,
                    "conversation_id": result.conversation_id,
                    "test_case_key": result.conversation.test_case_key,
                    "user_type": result.conversation.user_type,
                    "evidence_quote": evidence.quote_text,
                }
            )
        return rows

    def _evidence_json(self, evidence: EvidenceItem) -> dict:
        return {
            "id": evidence.id,
            "conversation_id": evidence.conversation_id,
            "check_result_id": evidence.check_result_id,
            "criterion_id": evidence.criterion_id,
            "criterion_key": evidence.criterion_key,
            "criterion_name": evidence.criterion_name,
            "turn_ids": evidence.turn_ids,
            "quote_text": evidence.quote_text,
            "judgement": evidence.judgement,
            "deduction_reason": evidence.deduction_reason,
        }

    def _user_type_breakdown(
        self,
        evaluation_results: list[EvaluationResult],
        deductions: list[CheckResult],
    ) -> list[dict]:
        results_by_type = defaultdict(list)
        for result in evaluation_results:
            results_by_type[result.user_type].append(result)

        issues_by_type = defaultdict(set)
        deductions_by_type = defaultdict(float)
        for deduction in deductions:
            user_type = deduction.conversation.user_type
            issues_by_type[user_type].add(deduction.criterion_name)
            deductions_by_type[user_type] += float(deduction.score_delta)

        rows = []
        for user_type, results in sorted(results_by_type.items()):
            rows.append(
                {
                    "user_type": user_type,
                    "avg_score": max(0.0, _round_score(100.0 + deductions_by_type[user_type])),
                    "conversation_count": len(results),
                    "risk_level": _risk_level(results),
                    "main_issues": sorted(issues_by_type[user_type])[:5],
                }
            )
        return rows

    def _optimization_suggestions(self, failed_nodes: list[dict]) -> list[dict]:
        suggestions = []
        seen = set()
        for index, node in enumerate(failed_nodes[:5], start=1):
            key = node["criterion_key"]
            if key in seen:
                continue
            seen.add(key)
            suggestions.append(
                {
                    "priority": index,
                    "category": node["category"],
                    "suggestion": (
                        f"针对「{node['criterion_name']}」补强话术或流程约束，"
                        f"避免再次出现：{node['reason']}"
                    ),
                    "related_criteria": [key],
                }
            )
        if not suggestions:
            suggestions.append(
                {
                    "priority": 1,
                    "category": "overall",
                    "suggestion": "当前用户可见报告未发现证据充分的扣分项，建议保持现有任务话术并继续观察边界场景。",
                    "related_criteria": [],
                }
            )
        return suggestions

    def _aggregate_failed_nodes_for_markdown(self, failed_nodes: list[dict]) -> list[dict]:
        grouped = {}
        for node in failed_nodes:
            key = node["criterion_key"]
            if key not in grouped:
                grouped[key] = {
                    **node,
                    "occurrence_count": 0,
                    "total_score_delta": 0.0,
                    "user_types": set(),
                }
            grouped[key]["occurrence_count"] += 1
            grouped[key]["total_score_delta"] += float(node["score_delta"])
            grouped[key]["user_types"].add(node["user_type"])
        rows = []
        for node in grouped.values():
            rows.append(
                {
                    **node,
                    "total_score_delta": _round_score(node["total_score_delta"]),
                    "user_types": sorted(node["user_types"]),
                }
            )
        return sorted(
            rows,
            key=lambda item: (item["severity"] != "fatal", item["total_score_delta"], item["criterion_key"]),
        )

    def _aggregate_evidence_for_markdown(self, evidence_items: list[dict]) -> list[dict]:
        grouped = {}
        for evidence in evidence_items:
            key = evidence["criterion_key"]
            if key not in grouped:
                grouped[key] = {
                    **evidence,
                    "occurrence_count": 0,
                }
            grouped[key]["occurrence_count"] += 1
        return sorted(grouped.values(), key=lambda item: item["criterion_key"])

    def _to_markdown(self, report_json: dict) -> str:
        grouped_failed_nodes = self._aggregate_failed_nodes_for_markdown(report_json["key_failed_nodes"])
        grouped_evidence_items = self._aggregate_evidence_for_markdown(report_json["evidence_items"])
        risk_level = report_json["risk_level"]
        lines = [
            "# 评测报告",
            "",
            "## 任务信息",
            "",
            f"- 任务名称：{report_json['task_info']['task_name']}",
            f"- 任务目标：{report_json['task_info'].get('goal') or '-'}",
            f"- 来源类型：{_source_type_label(report_json['task_info'].get('source_type'))}",
            "",
            "## 总体结论",
            "",
            f"- 总体评分：{report_json['overall_score']} / 100",
            f"- 风险等级：{_risk_level_label(risk_level)}",
            f"- 任务完成：{report_json['task_completion_summary']['summary']}",
            "",
        ]
        if risk_level == "fatal_risk":
            if report_json["overall_score"] >= 80:
                conclusion = "结论：不建议上线。虽然整体得分较高，但命中严重风险规则，需要优先修复后再复测。"
            else:
                conclusion = "结论：不建议上线。当前总体评分较低且命中严重风险规则，需要优先修复后再复测。"
            lines.extend(
                [
                    conclusion,
                    "",
                ]
            )

        lines.extend(
            [
            "## 严重风险摘要",
            "",
            report_json["fatal_summary"],
            "",
            "## 维度得分",
            "",
            ]
        )
        for dimension, score in report_json["dimension_scores"].items():
            lines.append(f"- {_dimension_label(dimension)}：{score} / 100")

        lines.extend(["", "## 关键失败节点", ""])
        if grouped_failed_nodes:
            for node in grouped_failed_nodes:
                lines.extend(
                    [
                        f"- {node['criterion_key']}｜{node['criterion_name']}｜{node['severity']}",
                        f"  - 出现次数：{node['occurrence_count']}",
                        f"  - 累计扣分：{node['total_score_delta']}",
                        f"  - 代表原因：{node['reason']}",
                        f"  - 用户类型：{'、'.join(node['user_types'])}",
                        "  - 代表证据：",
                        "```text",
                        node["evidence_quote"],
                        "```",
                    ]
                )
        else:
            lines.append("- 未发现证据充分的用户可见失败节点。")

        lines.extend(["", "## 证据片段", ""])
        if grouped_evidence_items:
            for evidence in grouped_evidence_items:
                lines.extend(
                    [
                        f"### {evidence['criterion_key']} {evidence['criterion_name']}",
                        "",
                        f"- 出现次数：{evidence['occurrence_count']}",
                        "- 代表证据：",
                        "",
                        "```text",
                        evidence["quote_text"],
                        "```",
                        "",
                        f"- 判定：{evidence['judgement']}",
                        f"- 扣分原因：{evidence['deduction_reason']}",
                        "",
                    ]
                )
        else:
            lines.append("- 无用户可见扣分证据。")

        lines.extend(["", "## 扣分原因", ""])
        for reason in report_json["deduction_reasons"] or ["无用户可见扣分原因。"]:
            lines.append(f"- {reason}")

        lines.extend(["", "## 用户类型表现对比", ""])
        for item in report_json["user_type_breakdown"]:
            issues = "、".join(item["main_issues"]) if item["main_issues"] else "无主要扣分项"
            lines.append(
                f"- {item['user_type']}：{item['avg_score']} 分，"
                f"{item['conversation_count']} 段，风险 {_risk_level_label(item['risk_level'])}，主要问题：{issues}"
            )

        lines.extend(["", "## 优化建议", ""])
        for suggestion in report_json["optimization_suggestions"]:
            lines.append(f"- P{suggestion['priority']}：{suggestion['suggestion']}")

        return "\n".join(lines).strip() + "\n"


class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.task_service = EvaluationTaskService(db)
        self.generator = MarkdownReportGenerator()

    def generate(self, task_id: str) -> Report:
        task = self.task_service.get(task_id)
        existing_generated = self._latest_generated(task_id)
        if task.status != "evaluation_completed" and not (
            task.status == "completed" and existing_generated is not None
        ):
            raise DomainError("EVALUATION_NOT_COMPLETED", "自动评测尚未完成，无法生成报告", status_code=409)

        report = Report(task_id=task_id, report_type="markdown", status="pending")
        self.db.add(report)
        self.db.flush()
        try:
            content = self.generator.generate(
                task,
                self._task_spec(task_id),
                self._evaluation_results(task_id),
                self._check_results(task_id),
                self._evidence_items(task_id),
            )
            report.report_json = content.report_json
            report.markdown_content = content.markdown_content
            report.overall_score = content.report_json["overall_score"]
            report.dimension_scores = content.report_json["dimension_scores"]
            report.risk_level = content.report_json["risk_level"]
            report.fatal_summary = content.report_json["fatal_summary"]
            report.user_type_breakdown = content.report_json["user_type_breakdown"]
            report.status = "generated"
            report.generated_at = utc_now()
            report.failure_reason = None
            task.status = "completed"
            self.db.commit()
        except Exception as exc:
            report.status = "failed"
            report.failure_reason = str(exc)
            self.db.commit()
            raise DomainError("REPORT_GENERATION_FAILED", "报告生成失败", status_code=500) from exc

        return self.get_latest(task_id)

    def get_latest(self, task_id: str) -> Report:
        self.task_service.get(task_id)
        report = self._latest_generated(task_id)
        if report is None:
            raise DomainError("REPORT_NOT_FOUND", "未找到已生成报告", status_code=404)
        return report

    def get_markdown(self, task_id: str) -> dict:
        report = self.get_latest(task_id)
        return {
            "report_id": report.id,
            "task_id": report.task_id,
            "markdown_content": report.markdown_content or "",
        }

    def _latest_generated(self, task_id: str) -> Report | None:
        return self.db.scalars(
            select(Report)
            .options(selectinload(Report.task))
            .where(Report.task_id == task_id, Report.status == "generated")
            .order_by(Report.generated_at.desc(), Report.created_at.desc(), Report.id.desc())
        ).first()

    def _task_spec(self, task_id: str) -> TaskSpec | None:
        return self.db.scalars(
            select(TaskSpec)
            .where(TaskSpec.task_id == task_id)
            .order_by(TaskSpec.version.desc(), TaskSpec.created_at.desc())
        ).first()

    def _evaluation_results(self, task_id: str) -> list[EvaluationResult]:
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

    def _check_results(self, task_id: str) -> list[CheckResult]:
        return list(
            self.db.scalars(
                select(CheckResult)
                .options(
                    selectinload(CheckResult.criterion),
                    selectinload(CheckResult.conversation).selectinload(Conversation.test_case),
                )
                .where(CheckResult.task_id == task_id)
                .order_by(CheckResult.created_at)
            )
        )

    def _evidence_items(self, task_id: str) -> list[EvidenceItem]:
        return list(
            self.db.scalars(
                select(EvidenceItem)
                .options(selectinload(EvidenceItem.criterion))
                .where(EvidenceItem.task_id == task_id)
                .order_by(EvidenceItem.created_at)
            )
        )
