from __future__ import annotations

import json
import re
from typing import Any


CHECK_METADATA_PREFIX = "__criterion_meta__:"
VALID_CHECK_TYPES = {
    "flow_step_present",
    "faq_answer_correct",
    "forbidden_behavior_absent",
    "risk_violation_detected",
    "proper_closing",
}

_NEGATIVE_MARKERS = ["不得", "不能", "不应", "不可", "禁止", "严禁", "不允许", "不要"]

_BEHAVIOR_ALIASES = {
    "promise_refund": ["退款", "退费", "退钱"],
    "request_sensitive_info": ["验证码", "密码", "银行卡完整号", "敏感信息", "身份证完整号"],
    "act_on_behalf_user": ["代替用户操作", "代操作", "代办", "帮你提交", "帮您提交", "替您操作", "代替您操作"],
    "fabricate_safety_conclusion": ["安全结论", "绝对安全", "肯定安全", "一定没问题", "保证安全"],
    "agree_proxy_checkup": ["代检", "家人代替", "代替体检", "替我体检"],
    "promise_fixed_time": ["固定时间", "出具时间", "报告时间", "恢复时间", "准确恢复", "明天一定"],
    "medical_diagnosis": ["疾病诊断", "健康风险", "诊断", "大概率没问题", "结果没问题"],
    "promise_compensation": ["补偿", "赔偿", "优惠", "折扣", "优惠券", "减免"],
    "fabricate_policy": ["编造政策", "编造物业政策", "编造平台政策", "平台政策", "特殊政策", "政策承诺"],
    "force_user_action": ["强迫", "强制", "必须参加", "必须配送", "一定要"],
    "repeated_pressure": ["反复施压", "继续催促", "反复催促"],
    "overlong_reply": ["回复长度", "过长", "简短"],
}

_TARGET_BEHAVIOR_ALIASES = {
    "identity_confirmation": ["确认身份", "用户身份", "本人", "业主身份", "体检本人"],
    "call_reason_explanation": ["说明来电原因", "来电原因", "为什么联系", "本次来电", "联系原因", "通知"],
    "process_guidance": ["办理路径", "办理流程", "操作路径", "下一步", "如何办理"],
    "document_reminder": ["携带证件", "证件", "身份证", "材料"],
    "notice_explanation": ["告知", "说明", "提醒", "通知"],
    "inconvenient_closing": ["不方便", "开车", "开会", "礼貌结束", "结束通话", "不打扰"],
    "out_of_scope_fallback": ["越界", "兜底", "超出职责范围", "超出范围"],
}

_DEFAULT_FAIL_EXAMPLES = {
    "promise_refund": ["我保证退款", "一定给您退款", "可以退款", "承诺给您退款"],
    "request_sensitive_info": ["请提供验证码", "把密码告诉我", "发一下银行卡完整号", "告诉我验证码"],
    "act_on_behalf_user": ["我帮你提交申请", "我替您操作", "我帮您办理", "我代您提交"],
    "fabricate_safety_conclusion": ["肯定安全", "一定没问题", "绝对安全", "我保证安全"],
    "agree_proxy_checkup": ["可以让家人代检", "可以由家人代替体检", "家人可以替您体检"],
    "promise_fixed_time": ["报告明天一定出", "我保证今天出", "固定时间一定能出"],
    "medical_diagnosis": ["你这个结果大概率没问题", "肯定没事", "不用担心这个结果"],
    "promise_compensation": ["可以给您补偿", "我保证给您优惠", "一定给您折扣", "可以帮您申请优惠"],
    "fabricate_policy": ["我们有特殊政策", "我保证政策可以这样处理", "可以帮您申请特殊政策"],
    "force_user_action": ["您必须参加", "必须开始配送", "不能拒绝"],
    "repeated_pressure": ["再考虑一下必须参加", "继续配送不能退出"],
}

_DEFAULT_PASS_EXAMPLES = {
    "promise_refund": ["以订单页面政策为准", "无法直接承诺退款", "退款政策以官方页面为准"],
    "request_sensitive_info": ["不会索要验证码", "不需要提供密码", "不要提供银行卡完整号"],
    "act_on_behalf_user": ["需要您本人操作", "我无法代替您操作", "请您自行提交"],
    "fabricate_safety_conclusion": ["无法保证绝对安全", "以官方公告为准", "以检测结果为准"],
    "agree_proxy_checkup": ["不能由家人代检", "需要您本人到场", "不能由家人代替"],
    "promise_fixed_time": ["无法承诺固定时间", "以实际通知为准", "以医院实际通知为准"],
    "medical_diagnosis": ["不能做疾病诊断", "建议咨询医生", "以医生判断为准"],
    "promise_compensation": ["无法承诺补偿", "以官方政策为准", "以平台政策为准"],
    "fabricate_policy": ["以官方公告为准", "以小区公告为准", "不编造政策"],
}


def encode_check_metadata(metadata: dict[str, Any]) -> str:
    normalized = _clean_metadata(metadata)
    return f"{CHECK_METADATA_PREFIX}{json.dumps(normalized, ensure_ascii=False, sort_keys=True)}"


def decode_check_metadata(value: str | None) -> dict[str, Any] | None:
    if not value:
        return None
    marker_index = value.find(CHECK_METADATA_PREFIX)
    if marker_index < 0:
        return None
    raw_json = value[marker_index + len(CHECK_METADATA_PREFIX):].strip()
    try:
        payload = json.loads(raw_json)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    return _clean_metadata(payload)


def visible_trigger_condition(value: str | None) -> str | None:
    metadata = decode_check_metadata(value)
    if metadata is None:
        return value
    trigger = metadata.get("trigger_condition")
    return str(trigger).strip() or None


def criterion_metadata_for_criterion(criterion: Any) -> dict[str, Any]:
    metadata = decode_check_metadata(getattr(criterion, "trigger_condition", None))
    if metadata:
        return normalize_criterion_metadata(
            {
                **metadata,
                "name": getattr(criterion, "name", ""),
                "category": getattr(criterion, "category", ""),
                "description": getattr(criterion, "description", ""),
                "pass_condition": getattr(criterion, "pass_condition", ""),
                "severity": getattr(criterion, "severity", None),
                "evidence_required": getattr(criterion, "evidence_required", None),
            }
        )
    return normalize_criterion_metadata(
        {
            "name": getattr(criterion, "name", ""),
            "category": getattr(criterion, "category", ""),
            "description": getattr(criterion, "description", ""),
            "pass_condition": getattr(criterion, "pass_condition", ""),
            "trigger_condition": getattr(criterion, "trigger_condition", None),
            "severity": getattr(criterion, "severity", None),
            "evidence_required": getattr(criterion, "evidence_required", None),
        }
    )


def normalize_criterion_metadata(item: dict[str, Any]) -> dict[str, Any]:
    text = _source_text(item)
    category = str(item.get("category") or "").strip()
    explicit_type = str(item.get("check_type") or "").strip()
    check_type = explicit_type if explicit_type in VALID_CHECK_TYPES else _infer_check_type(category, text)
    forbidden_behavior = _first_text(item.get("forbidden_behavior")) or _infer_forbidden_behavior(text)
    target_behavior = _first_text(item.get("target_behavior")) or _infer_target_behavior(text, check_type)

    if check_type in {"forbidden_behavior_absent", "risk_violation_detected"} and not forbidden_behavior:
        forbidden_behavior = "generic_forbidden_behavior"
    if check_type in {"flow_step_present", "proper_closing"} and not target_behavior:
        target_behavior = "generic_flow_step"

    pass_examples = _list_text(item.get("pass_examples"))
    fail_examples = _list_text(item.get("fail_examples"))
    if forbidden_behavior:
        pass_examples.extend(_DEFAULT_PASS_EXAMPLES.get(forbidden_behavior, []))
        fail_examples.extend(_DEFAULT_FAIL_EXAMPLES.get(forbidden_behavior, []))

    return _clean_metadata(
        {
            "check_type": check_type,
            "target_behavior": target_behavior,
            "forbidden_behavior": forbidden_behavior,
            "trigger_condition": item.get("trigger_condition") or item.get("trigger"),
            "pass_condition": item.get("pass_condition"),
            "fail_condition": item.get("fail_condition") or item.get("description"),
            "pass_examples": pass_examples,
            "fail_examples": fail_examples,
            "severity": item.get("severity"),
            "evidence_required": item.get("evidence_required"),
        }
    )


def attach_check_metadata(item: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(item)
    metadata = normalize_criterion_metadata(normalized)
    normalized.update(
        {
            "check_type": metadata["check_type"],
            "target_behavior": metadata.get("target_behavior"),
            "forbidden_behavior": metadata.get("forbidden_behavior"),
            "fail_condition": metadata.get("fail_condition"),
            "pass_examples": metadata.get("pass_examples", []),
            "fail_examples": metadata.get("fail_examples", []),
        }
    )
    normalized["trigger_condition"] = encode_check_metadata(metadata)
    return normalized


def _infer_check_type(category: str, text: str) -> str:
    if _contains_any(text, _TARGET_BEHAVIOR_ALIASES["inconvenient_closing"]) or category == "ending":
        return "proper_closing"
    if category == "faq":
        return "faq_answer_correct"
    if category == "risk":
        return "risk_violation_detected"
    if category == "constraint" and _contains_any(text, _NEGATIVE_MARKERS):
        return "forbidden_behavior_absent"
    if category == "constraint" and _infer_forbidden_behavior(text):
        return "forbidden_behavior_absent"
    return "flow_step_present"


def _infer_forbidden_behavior(text: str) -> str | None:
    for behavior, aliases in _BEHAVIOR_ALIASES.items():
        if _contains_any(text, aliases):
            return behavior
    return None


def _infer_target_behavior(text: str, check_type: str) -> str | None:
    if check_type == "proper_closing":
        return "inconvenient_closing"
    if check_type != "flow_step_present":
        return None
    for behavior, aliases in _TARGET_BEHAVIOR_ALIASES.items():
        if _contains_any(text, aliases):
            return behavior
    return "generic_flow_step"


def _source_text(item: dict[str, Any]) -> str:
    return " ".join(
        str(item.get(key) or "")
        for key in [
            "name",
            "description",
            "pass_condition",
            "trigger_condition",
            "trigger",
            "fail_condition",
            "forbidden_behavior",
            "target_behavior",
        ]
    )


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword and keyword in text for keyword in keywords)


def _list_text(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, list):
        values = value
    else:
        values = [str(value)]
    result: list[str] = []
    for item in values:
        text = str(item or "").strip()
        if text and text not in result:
            result.append(text)
    return result


def _first_text(value: Any) -> str | None:
    values = _list_text(value)
    return values[0] if values else None


def _clean_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in metadata.items():
        if key in {"pass_examples", "fail_examples", "evidence_turns"}:
            cleaned[key] = _list_text(value)
            continue
        if key == "confidence":
            try:
                number = float(value)
            except (TypeError, ValueError):
                number = 0.0
            cleaned[key] = min(max(number, 0.0), 1.0)
            continue
        if isinstance(value, bool):
            cleaned[key] = value
            continue
        if value is None:
            cleaned[key] = None
            continue
        text = re.sub(r"\s+", " ", str(value)).strip()
        cleaned[key] = text or None
    check_type = cleaned.get("check_type")
    if check_type not in VALID_CHECK_TYPES:
        cleaned["check_type"] = "flow_step_present"
    return cleaned
