#!/usr/bin/env python3
"""Render a normalized Skill analysis as one standalone HTML file."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit


REQUIRED_TOP_LEVEL = {
    "meta",
    "summary",
    "usage_environment",
    "invocation",
    "first_use",
    "structure",
    "triggers",
    "workflow",
    "workflow_preview",
    "components",
    "dependencies",
    "strengths",
    "limitations",
    "lessons",
    "alternatives",
    "next_actions",
    "coverage",
    "evidence",
}
CONFIDENCE_VALUES = {"high", "medium", "low", "unknown"}
SCENE_TYPES = {
    "collaboration_chat",
    "sequential_pipeline",
    "review_editorial",
    "evidence_board",
    "guided_interview",
    "monitoring_room",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a self-contained HTML explanation from report JSON."
    )
    parser.add_argument("report_json", help="Normalized report JSON")
    parser.add_argument("output_html", help="Destination HTML")
    parser.add_argument("--template", help="Override the bundled HTML template")
    return parser.parse_args()


def fail(message: str) -> "NoReturn":
    print(f"build_report: {message}", file=sys.stderr)
    raise SystemExit(2)


def normalized_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    return text.replace("\u2014", "-").replace("\u2013", "-")


def esc(value: Any) -> str:
    return html.escape(normalized_text(value), quote=True)


def safe_id(value: str, prefix: str = "item") -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", normalized_text(value).lower()).strip("-")
    return f"{prefix}-{slug or 'unknown'}"


def text_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [normalized_text(item) for item in value if normalized_text(item).strip()]


def object_list(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def validate_report(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        fail("report JSON must be an object")
    missing = sorted(REQUIRED_TOP_LEVEL - set(data))
    if missing:
        fail(f"missing top-level fields: {', '.join(missing)}")
    if (
        not isinstance(data["meta"], dict)
        or not isinstance(data["summary"], dict)
        or not isinstance(data["usage_environment"], dict)
        or not isinstance(data["invocation"], dict)
        or not isinstance(data["first_use"], dict)
        or not isinstance(data["workflow_preview"], dict)
        or not isinstance(data["structure"], dict)
    ):
        fail(
            "meta, summary, usage_environment, invocation, first_use, "
            "workflow_preview, and structure must be objects"
        )
    for collection in (
        "triggers",
        "workflow",
        "components",
        "dependencies",
        "strengths",
        "limitations",
        "lessons",
        "alternatives",
        "next_actions",
        "evidence",
    ):
        if not isinstance(data[collection], list):
            fail(f"{collection} must be an array")
    for path, value in (
        ("meta.title", data["meta"].get("title")),
        ("meta.skill_name", data["meta"].get("skill_name")),
        ("summary.one_liner", data["summary"].get("one_liner")),
    ):
        if not isinstance(value, str) or not value.strip():
            fail(f"{path} must be a non-empty string")
    confidence = data["meta"].get("confidence", "unknown")
    if confidence not in CONFIDENCE_VALUES:
        fail(f"meta.confidence must be one of {sorted(CONFIDENCE_VALUES)}")
    repository_url = normalized_text(data["meta"].get("repository_url")).strip()
    if repository_url and not safe_github_url(repository_url):
        fail("meta.repository_url must be an https://github.com/ URL")
    invocation = data["invocation"]
    invocation_status = normalized_text(invocation.get("status")).lower()
    if invocation_status not in {"direct", "adaptation_needed", "unknown"}:
        fail("invocation.status must be direct, adaptation_needed, or unknown")
    compatibility = data["usage_environment"].get("compatibility")
    compatibility_status = (
        normalized_text(compatibility.get("status")).lower()
        if isinstance(compatibility, dict)
        else ""
    )
    if compatibility_status and invocation_status != compatibility_status:
        fail("invocation.status must match usage_environment.compatibility.status")
    primary = invocation.get("primary")
    if invocation_status == "unknown":
        if primary is not None:
            fail("invocation.primary must be null when status is unknown")
    elif not isinstance(primary, dict) or not normalized_text(
        primary.get("phrase")
    ).strip():
        fail("invocation.primary needs a phrase for direct or adaptation_needed status")
    for field in ("alternatives", "subskills"):
        value = invocation.get(field)
        if not isinstance(value, list) or len(object_list(value)) != len(value):
            fail(f"invocation.{field} must contain only objects")
    for index, subskill in enumerate(object_list(invocation.get("subskills"))):
        relationship = normalized_text(subskill.get("relationship")).lower()
        phrase = normalized_text(subskill.get("phrase")).strip()
        if relationship not in {"direct", "automatic", "unknown"}:
            fail(f"invocation.subskills[{index}].relationship is unsupported")
        if relationship == "direct" and not phrase:
            fail(f"invocation.subskills[{index}] direct relationship needs a phrase")
        if relationship in {"automatic", "unknown"} and phrase:
            fail(
                f"invocation.subskills[{index}] {relationship} relationship cannot have a phrase"
            )
    scene = data.get("scene_explanation")
    if scene is not None:
        if not isinstance(scene, dict):
            fail("scene_explanation must be an object or null")
        if normalized_text(scene.get("type")).lower() not in SCENE_TYPES:
            fail(f"scene_explanation.type must be one of {sorted(SCENE_TYPES)}")
        for index, actor in enumerate(object_list(scene.get("actors"))):
            explain_name = actor.get("explain_technical_name", False)
            if not isinstance(explain_name, bool):
                fail(
                    "scene_explanation.actors"
                    f"[{index}].explain_technical_name must be a boolean"
                )
            if explain_name and not normalized_text(
                actor.get("technical_name")
            ).strip():
                fail(
                    "scene_explanation.actors"
                    f"[{index}] needs a non-empty technical_name when "
                    "explain_technical_name is true"
                )
        for index, event in enumerate(object_list(scene.get("events"))):
            explain_action = event.get("explain_technical_action", False)
            if not isinstance(explain_action, bool):
                fail(
                    "scene_explanation.events"
                    f"[{index}].explain_technical_action must be a boolean"
                )
            if explain_action and not normalized_text(
                event.get("technical_action")
            ).strip():
                fail(
                    "scene_explanation.events"
                    f"[{index}] needs a non-empty technical_action when "
                    "explain_technical_action is true"
                )
    glossary = data.get("glossary", [])
    if not isinstance(glossary, list):
        fail("glossary must be an array")
    if len(object_list(glossary)) != len(glossary):
        fail("glossary must contain only objects")
    if len(glossary) > 20:
        fail("glossary must contain at most twenty terms")
    glossary_ids: set[str] = set()
    glossary_spellings: set[str] = set()
    for index, item in enumerate(object_list(glossary)):
        if not all(
            isinstance(item.get(field), str) and normalized_text(item.get(field)).strip()
            for field in ("id", "term", "plain_explanation")
        ):
            fail(f"glossary[{index}] needs id, term, and plain_explanation")
        term_id = normalized_text(item.get("id")).strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]+", term_id):
            fail(f"glossary[{index}].id contains unsupported characters")
        if term_id in glossary_ids:
            fail(f"glossary[{index}].id duplicates {term_id}")
        glossary_ids.add(term_id)
        aliases = item.get("aliases")
        if not isinstance(aliases, list) or any(
            not isinstance(alias, str) or not alias.strip() for alias in aliases
        ):
            fail(f"glossary[{index}].aliases must contain non-empty strings")
        for spelling in [item["term"], *aliases]:
            folded = normalized_text(spelling).strip().casefold()
            if folded in glossary_spellings:
                fail(f"glossary[{index}] repeats another term or alias")
            glossary_spellings.add(folded)
        if not isinstance(item.get("context_explanation"), str):
            fail(f"glossary[{index}].context_explanation must be a string")
        if not isinstance(item.get("evidence_ids"), list):
            fail(f"glossary[{index}].evidence_ids must be an array")

    evidence = object_list(data["evidence"])
    evidence_ids = {normalized_text(item.get("id")) for item in evidence}
    if "" in evidence_ids:
        fail("every evidence item needs a non-empty id")
    invalid_evidence_ids = sorted(
        evidence_id
        for evidence_id in evidence_ids
        if not re.fullmatch(r"[A-Za-z0-9_-]+", evidence_id)
    )
    if invalid_evidence_ids:
        fail(
            "evidence ids may contain only letters, numbers, underscores, and hyphens: "
            + ", ".join(invalid_evidence_ids)
        )
    if len(evidence_ids) != len(evidence):
        fail("evidence ids must be unique")

    referenced: set[str] = set()
    for collection in (
        "triggers",
        "workflow",
        "components",
        "dependencies",
        "strengths",
        "limitations",
        "lessons",
    ):
        for item in object_list(data[collection]):
            referenced.update(text_list(item.get("evidence_ids")))
    for item in object_list(data["structure"].get("nodes")):
        referenced.update(text_list(item.get("evidence_ids")))
    for item in object_list(data["first_use"].get("steps")):
        referenced.update(text_list(item.get("evidence_ids")))
    for item in object_list(data["first_use"].get("author_installation")):
        referenced.update(text_list(item.get("evidence_ids")))
    compatibility = data["usage_environment"].get("compatibility")
    if isinstance(compatibility, dict):
        referenced.update(text_list(compatibility.get("evidence_ids")))
        for item in object_list(compatibility.get("reasons")):
            referenced.update(text_list(item.get("evidence_ids")))
    invocation = data["invocation"]
    primary_invocation = invocation.get("primary")
    if isinstance(primary_invocation, dict):
        referenced.update(text_list(primary_invocation.get("evidence_ids")))
    for field in ("alternatives", "subskills"):
        for item in object_list(invocation.get(field)):
            referenced.update(text_list(item.get("evidence_ids")))
    for item in object_list(data["usage_environment"].get("declared_platforms")):
        referenced.update(text_list(item.get("evidence_ids")))
    for item in object_list(data["workflow_preview"].get("steps")):
        referenced.update(text_list(item.get("evidence_ids")))
    if isinstance(scene, dict):
        for field in ("actors", "events", "artifacts"):
            for item in object_list(scene.get(field)):
                referenced.update(text_list(item.get("evidence_ids")))
    for item in object_list(glossary):
        referenced.update(text_list(item.get("evidence_ids")))
    missing_evidence = sorted(referenced - evidence_ids)
    if missing_evidence:
        fail(f"unknown evidence ids referenced: {', '.join(missing_evidence)}")
    return data


def labels(language: str) -> dict[str, str]:
    if language.lower().startswith("zh"):
        return {
            "nav_label": "报告目录",
            "nav_short": "目录",
            "summary": "先用 30 秒看懂",
            "invocation": "怎么唤起它",
            "invocation_prompt": "你可以这样说",
            "invocation_documented": "作者提供",
            "invocation_derived": "根据触发描述整理",
            "invocation_other": "其他说法",
            "invocation_copy": "复制这句话",
            "invocation_copied": "已复制",
            "invocation_copy_failed": "复制失败，请手动选择",
            "invocation_unknown": "没有足够证据生成可靠调用语",
            "invocation_subskills": "它还会找谁帮忙",
            "subskill_direct": "可以单独使用",
            "subskill_automatic": "由主 Skill 自动调用",
            "subskill_unknown": "能否单独使用暂不确定",
            "subskill_timing": "什么时候会介入",
            "first_use": "首次使用",
            "first_use_status": "当前状态",
            "first_use_ready": "可直接开始",
            "first_use_needs_setup": "准备后可用",
            "first_use_incomplete": "能力不完整",
            "first_use_unknown": "无法确认",
            "first_use_required": "必须",
            "first_use_optional": "可选",
            "first_prompt": "第一次可以这样说",
            "first_use_unknowns": "还需要确认",
            "current_environment": "你正在使用",
            "declared_platforms": "作者明确支持",
            "compatibility_direct": "可以直接用",
            "compatibility_adaptation_needed": "可能需要改造",
            "compatibility_unknown": "暂时无法判断",
            "compatibility_reasons": "为什么这样判断",
            "author_installation": "查看作者安装说明",
            "author_command": "作者提供的命令",
            "trigger_judgment": "判断",
            "trigger_request": "用户可能会说",
            "trigger_reason": "为什么",
            "needs_context_trigger": "需要补充信息",
            "problem": "它为什么存在",
            "triggers": "什么时候该用它",
            "workflow": "一次任务怎么走完",
            "workflow_preview_static": "流程预演，未实际运行",
            "workflow_preview_partial": "部分预演，遇到外部能力会停下",
            "workflow_preview_executed": "实际演示",
            "workflow_preview_explanation_only": "只解释流程，不模拟结果",
            "example_source_bundled": "作者示例",
            "example_source_declared": "Skill 内置示例",
            "example_source_generated": "报告生成的示例",
            "example_source_none": "没有示例",
            "workflow_explanation": "流程讲解",
            "workflow_example": "具体例子",
            "example_user": "用户",
            "example_action": "它会",
            "example_result": "得到",
            "preview_blocked": "这里需要外部能力",
            "scene_provenance_inferred": "根据 Skill 规则还原",
            "scene_provenance_partial": "部分运行验证",
            "scene_provenance_executed": "真实运行记录",
            "scene_fit": "为什么用这个场景",
            "scene_full_workflow": "查看逐步说明",
            "scene_actor_fallback": "Skill",
            "scene_artifacts": "产生的内容",
            "scene_state_planned": "按规则会执行",
            "scene_state_completed": "已完成",
            "scene_state_blocked": "在这里停止",
            "scene_state_needs_authorization": "需要用户授权",
            "scene_from": "来自",
            "scene_to": "交给下一步",
            "scene_collected": "已经收集",
            "scene_result": "这一步得到",
            "scene_replay": "重播对话",
            "scene_activity": "动作记录",
            "term_plain_explanation": "通俗解释",
            "term_technical_name": "准确名称",
            "components": "它由什么构成",
            "dependencies": "它依赖什么",
            "design_review": "Skill 设计体检",
            "strengths": "做得好",
            "limitations": "要小心",
            "lessons": "可以学",
            "review_how": "它怎么做",
            "review_benefit": "带来什么",
            "review_evidence": "证据在哪里",
            "review_when": "什么时候会出问题",
            "review_impact": "会造成什么影响",
            "review_fix": "可以怎么改",
            "review_pattern": "值得学什么",
            "review_why": "为什么有效",
            "review_reuse": "什么时候适合用",
            "alternatives": "还有哪些选择",
            "conclusion": "最后怎么判断",
            "evidence": "证据与覆盖范围",
            "observed": "直接看到",
            "inferred": "分析推断",
            "researched": "外部研究",
            "unknown": "尚不确定",
            "declared_trigger": "明确匹配",
            "inferred_trigger": "可能匹配",
            "non_trigger": "不应触发",
            "high": "高",
            "medium": "中",
            "low": "低",
            "required": "核心需要",
            "optional": "可选增强",
            "context": "环境或目标自带",
            "fallback": "缺少时",
            "data_access": "可接触的数据",
            "risk": "注意",
            "setup_note": "使用前准备",
            "authorization": "需要授权",
            "installation": "需要安装",
            "best_for": "适合",
            "not_for": "不适合",
            "next_actions": "接下来可以做",
            "before": "没有它时",
            "after": "使用它后",
            "audience": "适合谁",
            "confidence_label": "置信度",
            "repository": "查看源码",
            "collapse_nav": "收起目录",
            "expand_nav": "展开目录",
            "open_nav": "打开目录",
            "close_nav": "关闭目录",
            "source": "证据",
            "open_detail": "查看技术细节",
            "all": "全部",
            "input": "输入",
            "output": "输出",
            "workflow_details": "查看输入与输出",
            "mitigation": "建议处理",
            "copy_when": "适合借鉴",
            "watch": "注意",
            "best_at": "更擅长",
            "tradeoff": "代价",
            "limits": "检查限制",
            "skip": "跳到报告正文",
            "header_note": "一份通俗、可验证的 Agent Skill 导览。",
            "footer_note": "这是一个独立文件。关闭 JavaScript 后，核心内容仍然可以阅读。",
            "no_findings": "现有证据不足以支持这一部分。",
            "research_not_performed": "未进行外部竞品研究",
            "research_performed": "已核对公开来源",
            "direct": "直接竞品",
            "competitor": "同类工具",
            "substitute": "替代做法",
            "adjacent": "相邻选择",
            "files": "个文件",
            "coverage": "检查覆盖",
            "read": "已读取或抽样",
            "skipped": "未读取",
            "blind_spots": "仍然看不到",
            "validation": "验证状态",
            "validation_static": "静态校验",
            "validation_browser": "浏览器检查",
            "validation_runtime": "真实运行",
            "passed": "已通过",
            "partial": "部分完成",
            "failed": "未通过",
            "not_performed": "未进行",
            "retrieved": "检索日期",
            "evidence_count": "条证据",
            "external_sources": "外部来源",
            "unknown_source": "未知来源",
            "line_prefix": "第 ",
            "line_suffix": " 行",
        }
    return {
        "nav_label": "Report contents",
        "nav_short": "Contents",
        "summary": "Understand it in 30 seconds",
        "invocation": "How to invoke it",
        "invocation_prompt": "Try saying this",
        "invocation_documented": "Provided by the author",
        "invocation_derived": "Derived from trigger evidence",
        "invocation_other": "Other phrases",
        "invocation_copy": "Copy this phrase",
        "invocation_copied": "Copied",
        "invocation_copy_failed": "Copy failed; select the phrase manually",
        "invocation_unknown": "The evidence does not establish a reliable invocation phrase",
        "invocation_subskills": "Other Skills it may ask for help",
        "subskill_direct": "Can be used directly",
        "subskill_automatic": "Called automatically by the main Skill",
        "subskill_unknown": "Direct use cannot be confirmed",
        "subskill_timing": "When it steps in",
        "first_use": "First use",
        "first_use_status": "Current status",
        "first_use_ready": "Ready to start",
        "first_use_needs_setup": "Setup required",
        "first_use_incomplete": "Core capability incomplete",
        "first_use_unknown": "Cannot confirm",
        "first_use_required": "Required",
        "first_use_optional": "Optional",
        "first_prompt": "Try this first",
        "first_use_unknowns": "Still needs confirmation",
        "current_environment": "You are using",
        "declared_platforms": "Declared support",
        "compatibility_direct": "Ready to use",
        "compatibility_adaptation_needed": "May need adaptation",
        "compatibility_unknown": "Cannot confirm yet",
        "compatibility_reasons": "Why this conclusion",
        "author_installation": "Show the author's installation guide",
        "author_command": "Author command",
        "trigger_judgment": "Decision",
        "trigger_request": "What the user may say",
        "trigger_reason": "Why",
        "needs_context_trigger": "Needs more context",
        "problem": "Why it exists",
        "triggers": "When it should step in",
        "workflow": "How one task unfolds",
        "workflow_preview_static": "Workflow preview, not executed",
        "workflow_preview_partial": "Partial preview, stops at external capabilities",
        "workflow_preview_executed": "Executed demonstration",
        "workflow_preview_explanation_only": "Flow explanation only",
        "example_source_bundled": "Bundled example",
        "example_source_declared": "Skill example",
        "example_source_generated": "Report-generated example",
        "example_source_none": "No example",
        "workflow_explanation": "Flow explanation",
        "workflow_example": "Concrete example",
        "example_user": "User",
        "example_action": "It does",
        "example_result": "Result",
        "preview_blocked": "External capability required here",
        "scene_provenance_inferred": "Reconstructed from Skill rules",
        "scene_provenance_partial": "Partially runtime-verified",
        "scene_provenance_executed": "Runtime record",
        "scene_fit": "Why this scene fits",
        "scene_full_workflow": "Show the step-by-step explanation",
        "scene_actor_fallback": "Skill",
        "scene_artifacts": "Produced artifacts",
        "scene_state_planned": "Planned by the rules",
        "scene_state_completed": "Completed",
        "scene_state_blocked": "Stops here",
        "scene_state_needs_authorization": "User authorization required",
        "scene_from": "From",
        "scene_to": "Passed onward",
        "scene_collected": "Collected",
        "scene_result": "This step gets",
        "scene_replay": "Replay conversation",
        "scene_activity": "Activity",
        "term_plain_explanation": "Plain explanation",
        "term_technical_name": "Exact name",
        "components": "What it is made of",
        "dependencies": "What it depends on",
        "design_review": "Skill design check",
        "strengths": "Works well",
        "limitations": "Watch out",
        "lessons": "Worth reusing",
        "review_how": "How it works",
        "review_benefit": "What it improves",
        "review_evidence": "Where the evidence is",
        "review_when": "When it can fail",
        "review_impact": "What can happen",
        "review_fix": "How to improve it",
        "review_pattern": "What to learn",
        "review_why": "Why it works",
        "review_reuse": "When to reuse it",
        "alternatives": "Other ways to solve the job",
        "conclusion": "How to judge it",
        "evidence": "Evidence and coverage",
        "observed": "Observed",
        "inferred": "Inferred",
        "researched": "Researched",
        "unknown": "Unknown",
        "declared_trigger": "Declared match",
        "inferred_trigger": "Likely match",
        "non_trigger": "Should not trigger",
        "high": "High",
        "medium": "Medium",
        "low": "Low",
        "required": "Core requirement",
        "optional": "Optional enhancement",
        "context": "Environment or target-owned",
        "fallback": "When missing",
        "data_access": "Data access",
        "risk": "Watch",
        "setup_note": "Before use",
        "authorization": "Authorization required",
        "installation": "Installation required",
        "best_for": "Best for",
        "not_for": "Not for",
        "next_actions": "Next actions",
        "before": "Without it",
        "after": "With it",
        "audience": "For whom",
        "confidence_label": "Confidence",
        "repository": "View source",
        "collapse_nav": "Collapse contents",
        "expand_nav": "Expand contents",
        "open_nav": "Open contents",
        "close_nav": "Close contents",
        "source": "Evidence",
        "open_detail": "Open technical detail",
        "all": "All",
        "input": "Input",
        "output": "Output",
        "workflow_details": "Show input and output",
        "mitigation": "Mitigation",
        "copy_when": "Copy when",
        "watch": "Watch",
        "best_at": "Best at",
        "tradeoff": "Tradeoff",
        "limits": "Inspection limits",
        "skip": "Skip to report",
        "header_note": "A plain-language, evidence-backed walkthrough of one Agent Skill.",
        "footer_note": "This is a standalone file. Core content remains readable without JavaScript.",
        "no_findings": "The available evidence does not establish this section.",
        "research_not_performed": "No external competitor research performed",
        "research_performed": "Public sources checked",
        "direct": "Direct competitor",
        "competitor": "Comparable tool",
        "substitute": "Substitute",
        "adjacent": "Adjacent choice",
        "files": "files",
        "coverage": "Inspection coverage",
        "read": "read or sampled",
        "skipped": "not read",
        "blind_spots": "What remains unknown",
        "validation": "Validation status",
        "validation_static": "Static validation",
        "validation_browser": "Browser check",
        "validation_runtime": "Runtime verification",
        "passed": "Passed",
        "partial": "Partial",
        "failed": "Failed",
        "not_performed": "Not performed",
        "retrieved": "Retrieved",
        "evidence_count": "evidence",
        "external_sources": "External sources",
        "unknown_source": "Unknown source",
        "line_prefix": "line ",
        "line_suffix": "",
    }


def evidence_links(ids: Any, index: dict[str, int], label: str) -> str:
    links = []
    for evidence_id in text_list(ids):
        number = index.get(evidence_id)
        if number is None:
            continue
        links.append(
            f'<a class="evidence-ref" href="#evidence-{esc(evidence_id)}">'
            f"{esc(label)} {number}</a>"
        )
    return " ".join(links)


def detail_block(item: dict[str, Any], label: str) -> str:
    detail = normalized_text(item.get("detail"))
    if not detail:
        return ""
    return (
        f'<details class="technical-detail"><summary>{esc(label)}</summary>'
        f"<p>{esc(detail)}</p></details>"
    )


def confidence_badge(value: Any, copy: dict[str, str]) -> str:
    key = normalized_text(value or "unknown").lower()
    if key not in CONFIDENCE_VALUES:
        key = "unknown"
    return (
        f'<span class="confidence confidence-{esc(key)}">'
        f'{esc(copy.get(key, key))}</span>'
    )


def summary_sentences(value: Any) -> list[str]:
    text = normalized_text(value).strip()
    if not text:
        return []
    boundary = re.search(r"[。！？!?]|\.(?=\s)", text)
    if boundary and boundary.end() < len(text):
        first = text[: boundary.end()].strip()
        second = text[boundary.end() :].strip()
        if first and second:
            return [first, second]
    return [text]


def render_first_use(
    first_use: dict[str, Any],
    usage_environment: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    status = normalized_text(first_use.get("status") or "unknown").lower()
    if status not in {"ready", "needs_setup", "incomplete", "unknown"}:
        status = "unknown"
    status_label = copy.get(f"first_use_{status}", copy["first_use_unknown"])
    current_host = (
        usage_environment.get("current_host")
        if isinstance(usage_environment.get("current_host"), dict)
        else {}
    )
    compatibility = (
        usage_environment.get("compatibility")
        if isinstance(usage_environment.get("compatibility"), dict)
        else {}
    )
    compatibility_status = normalized_text(
        compatibility.get("status") or "unknown"
    ).lower()
    if compatibility_status not in {"direct", "adaptation_needed", "unknown"}:
        compatibility_status = "unknown"
    compatibility_label = copy[f"compatibility_{compatibility_status}"]
    compatibility_reasons = object_list(compatibility.get("reasons"))
    declared_platforms = object_list(usage_environment.get("declared_platforms"))

    reason_items = []
    for item in compatibility_reasons:
        technical = normalized_text(item.get("technical")).strip()
        technical_html = (
            f'<p class="compatibility-technical">{esc(technical)}</p>'
            if technical
            else ""
        )
        reason_items.append(
            "<li>"
            f'<p>{esc(item.get("plain"))}</p>{technical_html}'
            f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</li>"
        )
    declared_labels = [
        normalized_text(item.get("label")).strip()
        for item in declared_platforms
        if normalized_text(item.get("label")).strip()
    ]
    compatibility_detail = ""
    if reason_items or declared_labels:
        declared_html = ""
        if declared_labels:
            declared_html = (
                '<p class="declared-platforms">'
                f'<strong>{esc(copy["declared_platforms"])}:</strong> '
                f'{esc(", ".join(declared_labels))}</p>'
            )
        compatibility_detail = (
            '<details class="compatibility-detail">'
            f'<summary>{esc(copy["compatibility_reasons"])}</summary>'
            f"{declared_html}"
            + (f'<ul>{"".join(reason_items)}</ul>' if reason_items else "")
            + "</details>"
        )

    environment_html = (
        f'<div class="compatibility-summary" data-compatibility-status="{esc(compatibility_status)}">'
        '<div class="compatibility-host">'
        f'<span>{esc(copy["current_environment"])}</span>'
        f'<strong>{esc(current_host.get("label") or copy["unknown"])}</strong>'
        "</div>"
        '<div class="compatibility-conclusion">'
        f'<span>{esc(compatibility_label)}</span>'
        f'<p>{esc(compatibility.get("summary"))}</p>'
        "</div>"
        f"{compatibility_detail}</div>"
    )

    steps = object_list(first_use.get("steps"))[:5]
    start_step = next(
        (
            item
            for item in steps
            if normalized_text(item.get("kind")).lower() == "start"
        ),
        None,
    )
    setup_steps = [item for item in steps if item is not start_step]
    if not setup_steps and start_step:
        setup_steps = [start_step]
    step_html = []
    for index, item in enumerate(setup_steps, start=1):
        required = item.get("required") is True
        requirement_label = (
            copy["first_use_required"] if required else copy["first_use_optional"]
        )
        step_html.append(
            f'<li class="first-use-card" data-step-kind="{esc(item.get("kind"))}">'
            '<div class="first-use-card-head">'
            f'<span class="first-use-card-number" aria-hidden="true">{index}</span>'
            f'<h3>{esc(item.get("title"))}</h3>'
            f'<span class="first-use-requirement">{esc(requirement_label)}</span>'
            "</div>"
            f'<p>{esc(item.get("action"))}</p>'
            f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</li>"
        )

    unknowns = text_list(first_use.get("unknowns"))
    unknowns_html = ""
    if unknowns:
        unknowns_html = (
            '<details class="first-use-unknowns">'
            f'<summary>{esc(copy["first_use_unknowns"])}'
            f"<span>{len(unknowns)}</span></summary><ul>"
            + "".join(f"<li>{esc(item)}</li>" for item in unknowns)
            + "</ul></details>"
        )

    installation_items = object_list(first_use.get("author_installation"))
    installation_html = ""
    if installation_items:
        installation_rows = []
        for item in installation_items:
            command = normalized_text(item.get("command")).strip()
            command_html = (
                '<div class="author-install-command">'
                f'<span>{esc(copy["author_command"])}</span>'
                f"<code>{esc(command)}</code></div>"
                if command
                else ""
            )
            installation_rows.append(
                "<li>"
                '<div class="author-install-head">'
                f'<strong>{esc(item.get("title"))}</strong>'
                f'<span>{esc(item.get("platform"))}</span>'
                "</div>"
                f'<p>{esc(item.get("action"))}</p>'
                f"{command_html}"
                f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
                "</li>"
            )
        installation_html = (
            '<details class="author-installation">'
            f'<summary>{esc(copy["author_installation"])}</summary>'
            f'<ol>{"".join(installation_rows)}</ol></details>'
        )

    return (
        environment_html
        + f'<div class="first-use-overview" data-first-use-status="{esc(status)}">'
        f'<strong aria-label="{esc(copy["first_use_status"])}">{esc(status_label)}</strong>'
        f'<p>{esc(first_use.get("status_text"))}</p>'
        "</div>"
        f'<ol class="first-use-board">{"".join(step_html)}</ol>'
        + installation_html
        + unknowns_html
    )


def render_invocation(
    invocation: dict[str, Any],
    usage_environment: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    status = normalized_text(invocation.get("status", "unknown")).lower()
    status_label = {
        "direct": copy["compatibility_direct"],
        "adaptation_needed": copy["compatibility_adaptation_needed"],
        "unknown": copy["compatibility_unknown"],
    }.get(status, copy["compatibility_unknown"])
    host = usage_environment.get("current_host")
    host_label = (
        normalized_text(host.get("label")).strip()
        if isinstance(host, dict)
        else ""
    ) or copy["unknown"]
    primary = invocation.get("primary")
    primary_html = ""
    if isinstance(primary, dict) and normalized_text(primary.get("phrase")).strip():
        basis = normalized_text(primary.get("basis", "derived")).lower()
        basis_label = (
            copy["invocation_documented"]
            if basis == "documented"
            else copy["invocation_derived"]
        )
        primary_html = (
            '<div class="invocation-primary">'
            '<div class="invocation-eyebrow">'
            f'<span>{esc(copy["invocation_prompt"])}</span>'
            f'<span class="invocation-basis">{esc(basis_label)}</span>'
            "</div>"
            '<div class="invocation-phrase-row">'
            '<p class="invocation-phrase" id="invocation-primary-phrase">'
            f'{esc(primary.get("phrase"))}</p>'
            '<button class="invocation-copy" type="button" '
            'data-copy-invocation data-copy-target="invocation-primary-phrase" '
            f'data-copy-label="{esc(copy["invocation_copy"])}" '
            f'data-copied-label="{esc(copy["invocation_copied"])}" '
            f'data-copy-failed-label="{esc(copy["invocation_copy_failed"])}">'
            f'{esc(copy["invocation_copy"])}</button>'
            "</div>"
            '<span class="copy-feedback" aria-live="polite"></span>'
            f'<div class="item-meta">{evidence_links(primary.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</div>"
        )
    else:
        primary_html = (
            '<div class="invocation-primary invocation-primary-unknown">'
            f'<p>{esc(copy["invocation_unknown"])}</p>'
            "</div>"
        )

    alternatives = object_list(invocation.get("alternatives"))
    alternatives_html = ""
    if alternatives:
        items = []
        for item in alternatives:
            basis = normalized_text(item.get("basis", "derived")).lower()
            basis_label = (
                copy["invocation_documented"]
                if basis == "documented"
                else copy["invocation_derived"]
            )
            items.append(
                "<li>"
                '<div class="invocation-alternative-head">'
                f'<p>{esc(item.get("phrase"))}</p>'
                f'<span>{esc(basis_label)}</span>'
                "</div>"
                f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
                "</li>"
            )
        alternatives_html = (
            '<details class="invocation-alternatives">'
            f'<summary>{esc(copy["invocation_other"])} <span>{len(items)}</span></summary>'
            f'<ul>{"".join(items)}</ul>'
            "</details>"
        )

    subskills = object_list(invocation.get("subskills"))
    subskills_html = ""
    if subskills:
        items = []
        for index, item in enumerate(subskills, start=1):
            relationship = normalized_text(item.get("relationship", "unknown")).lower()
            relationship_label = {
                "direct": copy["subskill_direct"],
                "automatic": copy["subskill_automatic"],
                "unknown": copy["subskill_unknown"],
            }.get(relationship, copy["subskill_unknown"])
            phrase = normalized_text(item.get("phrase")).strip()
            phrase_html = ""
            if relationship == "direct" and phrase:
                target_id = f"subskill-invocation-{index}"
                phrase_html = (
                    '<div class="subskill-phrase-row">'
                    f'<p id="{target_id}">{esc(phrase)}</p>'
                    '<button class="invocation-copy" type="button" '
                    f'data-copy-invocation data-copy-target="{target_id}" '
                    f'data-copy-label="{esc(copy["invocation_copy"])}" '
                    f'data-copied-label="{esc(copy["invocation_copied"])}" '
                    f'data-copy-failed-label="{esc(copy["invocation_copy_failed"])}">'
                    f'{esc(copy["invocation_copy"])}</button>'
                    "</div>"
                    '<span class="copy-feedback" aria-live="polite"></span>'
                )
            items.append(
                f'<details class="invocation-subskill" data-relationship="{esc(relationship)}">'
                "<summary>"
                f'<span class="subskill-name">{esc(item.get("name"))}</span>'
                f'<span class="subskill-relationship">{esc(relationship_label)}</span>'
                "</summary>"
                '<div class="subskill-body">'
                f'<p class="subskill-timing"><span>{esc(copy["subskill_timing"])}</span>{esc(item.get("timing"))}</p>'
                f'<p class="subskill-note">{esc(item.get("note"))}</p>'
                f'{phrase_html}'
                f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
                "</div></details>"
            )
        subskills_html = (
            '<section class="invocation-subskills">'
            f'<h3>{esc(copy["invocation_subskills"])}</h3>'
            f'<div class="invocation-subskill-list">{"".join(items)}</div>'
            "</section>"
        )

    return (
        f'<div class="invocation-card" data-invocation-status="{esc(status)}">'
        f'{primary_html}'
        '<aside class="invocation-status">'
        f'<span>{esc(host_label)}</span>'
        f'<strong>{esc(status_label)}</strong>'
        f'<p>{esc(invocation.get("note"))}</p>'
        "</aside>"
        "</div>"
        f'{alternatives_html}'
        f'{subskills_html}'
    )


def render_summary(
    data: dict[str, Any], copy: dict[str, str], evidence_index: dict[str, int]
) -> tuple[str, str]:
    summary = data["summary"]
    workflow = object_list(data["workflow"])
    first_input = workflow[0].get("input") if workflow else copy["unknown"]
    final_output = workflow[-1].get("output") if workflow else copy["unknown"]
    sentences = summary_sentences(summary.get("one_liner"))
    sentence_html = "".join(
        f'<p class="one-liner-sentence{" one-liner-detail" if index else ""}">{esc(sentence)}</p>'
        for index, sentence in enumerate(sentences)
    )

    def fact(label: str, value: Any) -> str:
        return (
            '<div class="summary-fact">'
            '<div class="summary-fact-head">'
            f"<dt>{esc(label)}</dt>"
            "</div>"
            f"<dd>{esc(value or copy['unknown'])}</dd>"
            "</div>"
        )

    summary_html = (
        '<div class="summary-lead">'
        f'<div class="one-liner">{sentence_html}</div>'
        '<dl class="summary-facts">'
        f'{fact(copy["audience"], summary.get("audience"))}'
        f'{fact(copy["input"], first_input)}'
        f'{fact(copy["output"], final_output)}'
        "</dl></div>"
    )
    problem_html = (
        '<div class="before-after">'
        '<div class="state state-before">'
        f'<p class="state-label">{esc(copy["before"])}</p>'
        f'<p>{esc(summary.get("problem"))}</p>'
        "</div>"
        '<div class="state-arrow" aria-hidden="true">→</div>'
        '<div class="state state-after">'
        f'<p class="state-label">{esc(copy["after"])}</p>'
        f'<p>{esc(summary.get("one_liner"))}</p>'
        "</div></div>"
    )
    return summary_html, problem_html


def render_triggers(
    items: list[dict[str, Any]], copy: dict[str, str], evidence_index: dict[str, int]
) -> str:
    rows = []
    for item in items:
        kind = normalized_text(item.get("kind", "inferred"))
        kind_label = {
            "declared": copy["declared_trigger"],
            "inferred": copy["inferred_trigger"],
            "needs_context": copy["needs_context_trigger"],
            "non_trigger": copy["non_trigger"],
        }.get(kind, copy["inferred_trigger"])
        rows.append(
            f'<tr class="trigger-row" data-kind="{esc(kind)}">'
            f'<td class="trigger-decision" data-label="{esc(copy["trigger_judgment"])}">'
            f'<span class="trigger-kind">{esc(kind_label)}</span></td>'
            f'<td class="trigger-request" data-label="{esc(copy["trigger_request"])}">'
            f'<p class="trigger-phrase">“{esc(item.get("phrase"))}”</p></td>'
            f'<td class="trigger-reason" data-label="{esc(copy["trigger_reason"])}">'
            f'<p>{esc(item.get("why"))}</p></td>'
            f'<td class="trigger-evidence" data-label="{esc(copy["source"])}">'
            f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</td></tr>"
        )
    if not rows:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return (
        '<div class="trigger-table-wrap"><table class="trigger-table">'
        '<thead><tr>'
        f'<th scope="col">{esc(copy["trigger_judgment"])}</th>'
        f'<th scope="col">{esc(copy["trigger_request"])}</th>'
        f'<th scope="col">{esc(copy["trigger_reason"])}</th>'
        f'<th scope="col">{esc(copy["source"])}</th>'
        "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div>"
    )


def render_explainable_term(
    visible_text: Any,
    tooltip_title: Any,
    tooltip_body: Any,
    term_id: str,
    kind: str,
    context: Any = "",
) -> str:
    visible = normalized_text(visible_text).strip()
    title = normalized_text(tooltip_title).strip()
    body = normalized_text(tooltip_body).strip()
    context_text = normalized_text(context).strip()
    if not visible or not body or body.casefold() == visible.casefold():
        return esc(visible)
    safe_term_id = safe_id(term_id, "term-description")
    safe_kind = (
        kind if kind in {"plain_explanation", "technical_name"} else "plain_explanation"
    )
    return (
        f'<span class="explainable-term-wrap" data-term-kind="{esc(safe_kind)}">'
        f'<button class="explainable-term" type="button" aria-expanded="false" '
        f'aria-describedby="{safe_term_id}" data-explainable-term>{esc(visible)}</button>'
        f'<span class="explainable-term-description" id="{safe_term_id}" '
        f'data-term-description>'
        f'<span class="term-tooltip-heading">{esc(title)}</span>'
        f'<span class="term-tooltip-copy">{esc(body)}</span>'
        + (
            f'<span class="term-tooltip-context">{esc(context_text)}</span>'
            if context_text
            else ""
        )
        + "</span></span>"
    )


def render_plain_term(
    plain: Any,
    technical: Any,
    term_id: str,
    copy: dict[str, str],
) -> str:
    return render_explainable_term(
        plain,
        copy["term_technical_name"],
        technical,
        term_id,
        "technical_name",
    )


GLOSSARY_SKIP_TAGS = {
    "a",
    "button",
    "code",
    "footer",
    "nav",
    "pre",
    "script",
    "style",
    "summary",
}
GLOSSARY_VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}
GLOSSARY_SKIP_CLASSES = {
    "evidence-ref",
    "explainable-term-description",
    "explainable-term-wrap",
    "item-meta",
    "technical-term-wrap",
    "term-tooltip-content",
}


def glossary_boundary_ok(source: str, start: int, spelling: str) -> bool:
    if not spelling or not spelling[0].isascii():
        return True

    def is_ascii_word(character: str) -> bool:
        return character.isascii() and (character.isalnum() or character == "_")

    before = source[start - 1] if start > 0 else ""
    after_index = start + len(spelling)
    after = source[after_index] if after_index < len(source) else ""
    if spelling[0].isalnum() and before and is_ascii_word(before):
        return False
    if spelling[-1].isalnum() and after and is_ascii_word(after):
        return False
    return True


class GlossaryFragmentAnnotator(HTMLParser):
    def __init__(
        self,
        glossary: list[dict[str, Any]],
        scope: str,
        copy: dict[str, str],
    ) -> None:
        super().__init__(convert_charrefs=False)
        self.output: list[str] = []
        self.scope = safe_id(scope, "chapter")
        self.copy = copy
        self.blocked_stack: list[bool] = [False]
        self.marked_ids: set[str] = set()
        self.spellings: list[tuple[str, str, dict[str, Any]]] = []
        for item in glossary:
            item_id = normalized_text(item.get("id")).strip()
            for spelling in [
                normalized_text(item.get("term")).strip(),
                *[
                    normalized_text(alias).strip()
                    for alias in item.get("aliases", [])
                    if isinstance(alias, str)
                ],
            ]:
                if spelling:
                    self.spellings.append((item_id, spelling, item))

    def current_blocked(self) -> bool:
        return self.blocked_stack[-1]

    def blocks_content(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> bool:
        attributes = {name.lower(): value or "" for name, value in attrs}
        classes = set(attributes.get("class", "").split())
        return bool(
            tag in GLOSSARY_SKIP_TAGS
            or classes & GLOSSARY_SKIP_CLASSES
            or "data-explainable-term" in attributes
            or "data-term-description" in attributes
            or attributes.get("aria-hidden", "").lower() == "true"
        )

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        lowered = tag.lower()
        self.output.append(self.get_starttag_text() or f"<{tag}>")
        if lowered not in GLOSSARY_VOID_TAGS:
            self.blocked_stack.append(
                self.current_blocked() or self.blocks_content(lowered, attrs)
            )

    def handle_startendtag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        self.output.append(self.get_starttag_text() or f"<{tag} />")

    def handle_endtag(self, tag: str) -> None:
        self.output.append(f"</{tag}>")
        if tag.lower() not in GLOSSARY_VOID_TAGS and len(self.blocked_stack) > 1:
            self.blocked_stack.pop()

    def handle_entityref(self, name: str) -> None:
        self.output.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.output.append(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        self.output.append(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        self.output.append(f"<!{decl}>")

    def handle_pi(self, data: str) -> None:
        self.output.append(f"<?{data}>")

    def handle_data(self, data: str) -> None:
        if self.current_blocked() or not data.strip():
            self.output.append(data)
            return

        cursor = 0
        while cursor < len(data):
            candidate: tuple[int, int, str, str, dict[str, Any]] | None = None
            for item_id, spelling, item in self.spellings:
                if item_id in self.marked_ids:
                    continue
                position = data.find(spelling, cursor)
                while position >= 0 and not glossary_boundary_ok(
                    data, position, spelling
                ):
                    position = data.find(spelling, position + 1)
                if position < 0:
                    continue
                current = (position, -len(spelling), item_id, spelling, item)
                if candidate is None or current[:2] < candidate[:2]:
                    candidate = current
            if candidate is None:
                self.output.append(data[cursor:])
                break

            position, _, item_id, spelling, item = candidate
            self.output.append(data[cursor:position])
            visible = data[position : position + len(spelling)]
            self.output.append(
                render_explainable_term(
                    visible,
                    self.copy["term_plain_explanation"],
                    item.get("plain_explanation"),
                    f"{self.scope}-{item_id}",
                    "plain_explanation",
                    item.get("context_explanation"),
                )
            )
            self.marked_ids.add(item_id)
            cursor = position + len(spelling)


def annotate_glossary_fragment(
    fragment: str,
    glossary: list[dict[str, Any]],
    scope: str,
    copy: dict[str, str],
) -> str:
    if not glossary or not fragment:
        return fragment
    parser = GlossaryFragmentAnnotator(glossary, scope, copy)
    parser.feed(fragment)
    parser.close()
    return "".join(parser.output)


def scene_state_label(state: Any, copy: dict[str, str]) -> str:
    normalized = normalized_text(state or "planned").lower()
    return copy.get(f"scene_state_{normalized}", copy["scene_state_planned"])


def scene_actor_map(scene: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        normalized_text(item.get("id")): item
        for item in object_list(scene.get("actors"))
        if normalized_text(item.get("id")).strip()
    }


def scene_actor_name(
    actor: dict[str, Any] | None,
    copy: dict[str, str],
    term_id: str,
) -> str:
    if actor is None:
        return esc(copy["scene_actor_fallback"])
    if actor.get("explain_technical_name") is True:
        return render_plain_term(
            actor.get("plain_name"),
            actor.get("technical_name"),
            term_id,
            copy,
        )
    return esc(actor.get("plain_name"))


def scene_action(
    event: dict[str, Any],
    copy: dict[str, str],
    term_id: str,
) -> str:
    if event.get("explain_technical_action") is True:
        return render_plain_term(
            event.get("plain_action"),
            event.get("technical_action"),
            term_id,
            copy,
        )
    return esc(event.get("plain_action"))


def render_collaboration_chat(
    scene: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    actors = object_list(scene.get("actors"))
    actors_by_id = scene_actor_map(scene)
    lead_id = normalized_text(actors[0].get("id")) if actors else ""
    messages = []
    for index, event in enumerate(object_list(scene.get("events")), start=1):
        actor_id = normalized_text(event.get("actor_id"))
        actor = actors_by_id.get(actor_id)
        plain_name = normalized_text(
            actor.get("plain_name") if actor else copy["scene_actor_fallback"]
        )
        initial = plain_name[:1] or "S"
        message_class = " scene-chat-message--lead" if actor_id == lead_id else ""
        state = normalized_text(event.get("state") or "planned").lower()
        messages.append(
            f'<li class="scene-chat-message{message_class}" data-scene-state="{esc(state)}">'
            f'<span class="scene-avatar" aria-hidden="true">{esc(initial)}</span>'
            '<div class="scene-chat-bubble">'
            '<div class="scene-chat-speaker">'
            f'{scene_actor_name(actor, copy, f"chat-actor-{index}")}'
            f'<span>{esc(scene_state_label(state, copy))}</span>'
            "</div>"
            f'<p>{scene_action(event, copy, f"chat-action-{index}")}</p>'
            '<dl class="scene-io-compact">'
            f'<div><dt>{esc(copy["scene_from"])}</dt><dd>{esc(event.get("input"))}</dd></div>'
            f'<div><dt>{esc(copy["scene_to"])}</dt><dd>{esc(event.get("output"))}</dd></div>'
            "</dl>"
            f'<div class="item-meta">{evidence_links(event.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</div></li>"
        )
    return '<ol class="scene-chat">' + "".join(messages) + "</ol>"


def render_sequential_pipeline(
    scene: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    stations = []
    for index, event in enumerate(object_list(scene.get("events")), start=1):
        state = normalized_text(event.get("state") or "planned").lower()
        stations.append(
            f'<li class="scene-station" data-scene-state="{esc(state)}">'
            f'<span class="scene-station-number">{index}</span>'
            f'<h4>{scene_action(event, copy, f"pipeline-action-{index}")}</h4>'
            f'<p>{esc(event.get("output"))}</p>'
            '<dl class="scene-station-material">'
            f'<div><dt>{esc(copy["input"])}</dt><dd>{esc(event.get("input"))}</dd></div>'
            f'<div><dt>{esc(copy["output"])}</dt><dd>{esc(event.get("output"))}</dd></div>'
            "</dl>"
            f'<div class="item-meta">{evidence_links(event.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</li>"
        )
    artifacts = [
        (
            '<li>'
            f'<strong>{esc(item.get("name"))}</strong>'
            f'<span>{esc(item.get("role"))}</span>'
            f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</li>"
        )
        for item in object_list(scene.get("artifacts"))
    ]
    artifacts_html = (
        '<div class="scene-artifact-strip">'
        f'<span>{esc(copy["scene_artifacts"])}</span><ul>{"".join(artifacts)}</ul></div>'
        if artifacts
        else ""
    )
    return '<ol class="scene-pipeline">' + "".join(stations) + "</ol>" + artifacts_html


def render_review_editorial(
    scene: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    actors = object_list(scene.get("actors"))
    actor_cards = []
    for index, actor in enumerate(actors[:3], start=1):
        actor_cards.append(
            '<article class="scene-review-actor">'
            f'<strong>{scene_actor_name(actor, copy, f"review-actor-{index}")}</strong>'
            f'<p>{esc(actor.get("responsibility"))}</p>'
            f'<div class="item-meta">{evidence_links(actor.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</article>"
        )
    artifacts = object_list(scene.get("artifacts"))
    document_title = (
        normalized_text(artifacts[0].get("name"))
        if artifacts
        else normalized_text(scene.get("title"))
    )
    comments = []
    for index, event in enumerate(object_list(scene.get("events")), start=1):
        comments.append(
            '<li>'
            f'<span>{index}</span><div><strong>{scene_action(event, copy, f"review-action-{index}")}</strong>'
            f'<p>{esc(event.get("output"))}</p>'
            f'<div class="item-meta">{evidence_links(event.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</div></li>"
        )
    return (
        '<div class="scene-editorial">'
        f'<div class="scene-review-people">{"".join(actor_cards)}</div>'
        '<article class="scene-document">'
        f'<span>{esc(document_title)}</span>'
        '<div class="scene-document-lines" aria-hidden="true"><i></i><i></i><i></i><i></i></div>'
        f'<ol class="scene-review-comments">{"".join(comments)}</ol>'
        "</article></div>"
    )


def render_evidence_board(
    scene: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    notes = []
    for index, event in enumerate(object_list(scene.get("events")), start=1):
        notes.append(
            '<article class="scene-evidence-note">'
            f'<span>{index}</span>'
            f'<h4>{scene_action(event, copy, f"evidence-action-{index}")}</h4>'
            f'<p>{esc(event.get("output"))}</p>'
            f'<div class="item-meta">{evidence_links(event.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</article>"
        )
    artifacts = object_list(scene.get("artifacts"))
    conclusions = []
    for artifact in artifacts:
        conclusions.append(
            '<li>'
            f'<strong>{esc(artifact.get("name"))}</strong>'
            f'<span>{esc(artifact.get("role"))}</span>'
            f'<div class="item-meta">{evidence_links(artifact.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</li>"
        )
    if not conclusions:
        conclusions.append(
            f'<li><strong>{esc(scene.get("summary"))}</strong></li>'
        )
    return (
        '<div class="scene-evidence-board">'
        f'<div class="scene-evidence-notes">{"".join(notes)}</div>'
        '<div class="scene-evidence-conclusion">'
        f'<span>{esc(copy["scene_artifacts"])}</span>'
        f'<ul>{"".join(conclusions)}</ul></div></div>'
    )


def render_guided_interview(
    scene: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    actors_by_id = scene_actor_map(scene)
    exchanges = []
    collected = []
    for index, event in enumerate(object_list(scene.get("events")), start=1):
        actor = actors_by_id.get(normalized_text(event.get("actor_id")))
        state = normalized_text(event.get("state") or "planned").lower()
        exchanges.append(
            f'<li class="scene-interview-exchange" data-scene-exchange="{index}">'
            f'<div class="scene-interview-question" data-scene-message="question"><span>{scene_actor_name(actor, copy, f"interview-actor-{index}")}</span>'
            f'<p>{scene_action(event, copy, f"interview-action-{index}")}</p></div>'
            f'<div class="scene-interview-answer" data-scene-message="answer"><span>{esc(copy["scene_result"])}</span><p>{esc(event.get("output"))}</p></div>'
            "</li>"
        )
        collected.append(
            f'<li data-scene-collected-item data-scene-index="{index}" data-scene-state="{esc(state)}"><span>{index}</span><div>'
            f'<strong>{esc(event.get("input"))}</strong><p>{esc(event.get("output"))}</p>'
            f'<div class="item-meta">{evidence_links(event.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</div></li>"
        )
    return (
        '<div class="scene-interview">'
        '<div class="scene-interview-conversation" data-scene-playback>'
        '<div class="scene-interview-controls">'
        f'<button class="scene-interview-replay" type="button" data-scene-replay hidden>{esc(copy["scene_replay"])}</button>'
        '</div>'
        f'<ol class="scene-interview-chat">{"".join(exchanges)}</ol></div>'
        '<aside class="scene-collected">'
        f'<span>{esc(copy["scene_collected"])}</span>'
        f'<ol>{"".join(collected)}</ol></aside></div>'
    )


def render_monitoring_room(
    scene: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    artifacts = object_list(scene.get("artifacts"))
    if artifacts:
        monitors = [
            (
                '<article class="scene-monitor">'
                f'<span>{esc(item.get("role"))}</span><strong>{esc(item.get("name"))}</strong>'
                f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
                "</article>"
            )
            for item in artifacts[:4]
        ]
    else:
        monitors = [
            (
                '<article class="scene-monitor">'
                f'<span>{esc(copy["input"])}</span><strong>{esc(event.get("input"))}</strong>'
                "</article>"
            )
            for event in object_list(scene.get("events"))[:4]
        ]
    activity = []
    for index, event in enumerate(object_list(scene.get("events")), start=1):
        state = normalized_text(event.get("state") or "planned").lower()
        activity.append(
            f'<li data-scene-state="{esc(state)}"><i aria-hidden="true"></i><div>'
            f'<span>{esc(scene_state_label(state, copy))}</span>'
            f'<strong>{scene_action(event, copy, f"monitor-action-{index}")}</strong>'
            f'<p>{esc(event.get("output"))}</p>'
            f'<div class="item-meta">{evidence_links(event.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</div></li>"
        )
    return (
        '<div class="scene-control-room">'
        f'<div class="scene-monitor-grid">{"".join(monitors)}</div>'
        '<aside class="scene-activity">'
        f'<span>{esc(copy["scene_activity"])}</span>'
        f'<ol>{"".join(activity)}</ol></aside></div>'
    )


def render_scene_explanation(
    scene: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    scene_type = normalized_text(scene.get("type")).lower()
    renderers = {
        "collaboration_chat": render_collaboration_chat,
        "sequential_pipeline": render_sequential_pipeline,
        "review_editorial": render_review_editorial,
        "evidence_board": render_evidence_board,
        "guided_interview": render_guided_interview,
        "monitoring_room": render_monitoring_room,
    }
    renderer = renderers.get(scene_type)
    if renderer is None:
        return ""
    provenance = normalized_text(scene.get("provenance") or "inferred").lower()
    provenance_label = copy.get(
        f"scene_provenance_{provenance}",
        copy["scene_provenance_inferred"],
    )
    return (
        f'<section class="scene-explanation scene-{esc(scene_type)}" '
        f'data-scene-explanation data-scene-type="{esc(scene_type)}">'
        '<header class="scene-explanation-head">'
        '<div>'
        f'<span class="scene-provenance" data-scene-provenance="{esc(provenance)}">{esc(provenance_label)}</span>'
        f'<h3>{esc(scene.get("title"))}</h3>'
        f'<p>{esc(scene.get("summary"))}</p>'
        "</div>"
        '<details class="scene-fit">'
        f'<summary>{esc(copy["scene_fit"])}</summary>'
        f'<p>{esc(scene.get("fit_reason"))}</p>'
        "</details></header>"
        '<div class="scene-stage">'
        f"{renderer(scene, copy, evidence_index)}"
        "</div></section>"
    )


def render_workflow(
    items: list[dict[str, Any]],
    preview: dict[str, Any],
    scene: dict[str, Any] | None,
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    preview_mode = normalized_text(preview.get("mode") or "static").lower()
    if preview_mode not in {"static", "partial", "executed", "explanation_only"}:
        preview_mode = "static"
    example_source = normalized_text(preview.get("example_source") or "none").lower()
    if example_source not in {"bundled", "declared", "generated", "none"}:
        example_source = "none"
    preview_steps = object_list(preview.get("steps"))
    preview_by_id = {
        normalized_text(item.get("workflow_step_id")): item
        for item in preview_steps
        if normalized_text(item.get("workflow_step_id")).strip()
    }
    preview_header = (
        '<div class="workflow-preview-head">'
        '<div>'
        f'<span>{esc(copy[f"workflow_preview_{preview_mode}"])}</span>'
        f'<p>{esc(preview.get("scenario"))}</p>'
        "</div>"
        f'<strong>{esc(copy[f"example_source_{example_source}"])}</strong>'
        "</div>"
    )

    chunks = []
    for index, item in enumerate(items, start=1):
        optional = bool(item.get("optional"))
        step_id = normalized_text(item.get("id") or f"step-{index}")
        preview_item = preview_by_id.get(step_id)
        if preview_item is None and index <= len(preview_steps):
            preview_item = preview_steps[index - 1]
        if preview_item is None:
            preview_item = {}
        example = (
            preview_item.get("example")
            if isinstance(preview_item.get("example"), dict)
            else {}
        )
        example_status = normalized_text(example.get("status") or "simulated").lower()
        example_lines = []
        for label_key, field in (
            ("example_user", "user_input"),
            ("example_action", "skill_action"),
            ("example_result", "result"),
        ):
            value = normalized_text(example.get(field)).strip()
            if value:
                example_lines.append(
                    '<div class="workflow-example-line">'
                    f'<dt>{esc(copy[label_key])}</dt><dd>{esc(value)}</dd></div>'
                )
        if example_status == "blocked":
            example_lines.append(
                '<p class="workflow-blocked">'
                f'{esc(copy["preview_blocked"])}</p>'
            )
        explanation = normalized_text(
            preview_item.get("explanation") or item.get("purpose")
        ).strip()
        chunks.append(
            '<li class="journey-step workflow-pair">'
            f'<div class="journey-marker" data-journey-index="{index}" '
            f'aria-hidden="true"><span>{index}</span></div>'
            '<div class="journey-content workflow-explanation">'
            f'<span class="workflow-column-label">{esc(copy["workflow_explanation"])}</span>'
            f'<h3>{esc(item.get("action"))}</h3>'
            f'<p>{esc(explanation)}</p>'
            + (f'<p class="optional-note">{esc(copy["optional"])}</p>' if optional else "")
            + "</div>"
            + '<div class="workflow-example">'
            + f'<span class="workflow-column-label">{esc(copy["workflow_example"])}</span>'
            + (f'<dl>{"".join(example_lines)}</dl>' if example_lines else f'<p>{esc(copy["no_findings"])}</p>')
            + "</div>"
            + '<details class="journey-detail">'
            + f'<summary>{esc(copy["workflow_details"])}</summary>'
            + '<dl class="io-pair">'
            + f'<div><dt>{esc(copy["input"])}</dt><dd>{esc(item.get("input"))}</dd></div>'
            + f'<div><dt>{esc(copy["output"])}</dt><dd>{esc(item.get("output"))}</dd></div>'
            + "</dl>"
            + f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])} '
            + f'{evidence_links(preview_item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            + "</details>"
            + "</li>"
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    workflow_html = preview_header + '<ol class="journey">' + "".join(chunks) + "</ol>"
    if not isinstance(scene, dict):
        return workflow_html
    scene_html = render_scene_explanation(scene, copy, evidence_index)
    if not scene_html:
        return workflow_html
    return (
        scene_html
        + '<details class="workflow-full">'
        + f'<summary>{esc(copy["scene_full_workflow"])}</summary>'
        + f'<div class="workflow-full-content">{workflow_html}</div>'
        + "</details>"
    )


def render_components(
    items: list[dict[str, Any]], copy: dict[str, str], evidence_index: dict[str, int]
) -> str:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        path = normalized_text(item.get("path"))
        grouped[path.split("/", 1)[0]].append(item)
    chunks = []
    for group in sorted(grouped):
        children = []
        for item in sorted(grouped[group], key=lambda value: normalized_text(value.get("path"))):
            children.append(
                '<li>'
                f'<code>{esc(item.get("path"))}</code>'
                f'<p>{esc(item.get("role"))}</p>'
                f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
                "</li>"
            )
        chunks.append(
            '<details class="file-group">'
            f'<summary><span>{esc(group)}</span><span>{len(children)} {esc(copy["files"])}</span><span class="file-group-arrow" aria-hidden="true">›</span></summary>'
            f'<ul>{"".join(children)}</ul></details>'
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return '<div class="file-tree">' + "".join(chunks) + "</div>"


def dependency_group(kind: str) -> str:
    lowered = kind.lower()
    if "optional" in lowered:
        return "optional"
    if lowered in {"required", "runtime", "core", "required_tool"}:
        return "required"
    return "context"


def render_dependencies(
    items: list[dict[str, Any]], copy: dict[str, str], evidence_index: dict[str, int]
) -> str:
    controls = (
        f'<div class="filter-controls" aria-label="{esc(copy["dependencies"])}">'
        f'<button type="button" class="filter-button is-active" data-filter="all">{esc(copy["all"])}</button>'
        f'<button type="button" class="filter-button" data-filter="required">{esc(copy["required"])}</button>'
        f'<button type="button" class="filter-button" data-filter="optional">{esc(copy["optional"])}</button>'
        "</div>"
    )
    chunks = []
    for item in items:
        group = dependency_group(normalized_text(item.get("kind")))
        setup = item.get("setup") if isinstance(item.get("setup"), dict) else {}
        setup_badges = []
        if setup.get("authorization") is True:
            setup_badges.append(
                f'<span class="setup-badge setup-authorization">{esc(copy["authorization"])}</span>'
            )
        if setup.get("installation") is True:
            setup_badges.append(
                f'<span class="setup-badge setup-installation">{esc(copy["installation"])}</span>'
            )
        setup_note = normalized_text(setup.get("note")).strip()
        setup_html = ""
        if setup_note:
            setup_html = (
                f'<div><dt>{esc(copy["setup_note"])}</dt><dd>{esc(setup_note)}</dd></div>'
            )
        chunks.append(
            f'<article class="dependency" data-dependency-group="{esc(group)}" '
            f'data-requires-authorization="{str(setup.get("authorization") is True).lower()}" '
            f'data-requires-installation="{str(setup.get("installation") is True).lower()}">'
            '<div class="dependency-head">'
            f'<h3>{esc(item.get("name"))}</h3>'
            '<div class="dependency-status">'
            f'<span class="dependency-kind">{esc(copy.get(group, group))}</span>'
            f'{"".join(setup_badges)}'
            "</div>"
            "</div>"
            f'<p>{esc(item.get("purpose"))}</p>'
            '<dl class="dependency-notes">'
            f"{setup_html}"
            f'<div><dt>{esc(copy["data_access"])}</dt><dd>{esc(item.get("data_access"))}</dd></div>'
            f'<div><dt>{esc(copy["fallback"])}</dt><dd>{esc(item.get("fallback"))}</dd></div>'
            f'<div><dt>{esc(copy["risk"])}</dt><dd>{esc(item.get("risk"))}</dd></div>'
            "</dl>"
            f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</article>"
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return controls + '<div class="dependency-list">' + "".join(chunks) + "</div>"


def render_annotation_list(
    items: list[dict[str, Any]],
    copy: dict[str, str],
    evidence_index: dict[str, int],
    extra: str = "",
) -> str:
    chunks = []
    for item in items:
        extra_html = ""
        if extra == "limitation":
            extra_html = (
                f'<p class="mitigation"><strong>{esc(copy["mitigation"])}:</strong> {esc(item.get("mitigation"))}</p>'
                if item.get("mitigation")
                else ""
            )
        elif extra == "lesson":
            extra_html = "".join(
                [
                    f'<p><strong>{esc(copy["copy_when"])}:</strong> {esc(item.get("copy_when"))}</p>'
                    if item.get("copy_when")
                    else "",
                    f'<p><strong>{esc(copy["watch"])}:</strong> {esc(item.get("caution"))}</p>'
                    if item.get("caution")
                    else "",
                ]
            )
        chunks.append(
            '<article class="annotation">'
            f'<h3>{esc(item.get("title") or item.get("pattern"))}</h3>'
            f'<p>{esc(item.get("plain"))}</p>'
            f"{extra_html}{detail_block(item, copy['open_detail'])}"
            f'<div class="item-meta">{confidence_badge(item.get("confidence"), copy)}'
            f'{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</article>"
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return '<div class="annotation-list">' + "".join(chunks) + "</div>"


def review_columns(
    item: dict[str, Any], group: str, copy: dict[str, str]
) -> list[tuple[str, str]]:
    if group == "strengths":
        return [
            (
                copy["review_how"],
                normalized_text(item.get("mechanism") or item.get("detail") or item.get("plain")),
            ),
            (
                copy["review_benefit"],
                normalized_text(item.get("benefit") or item.get("plain")),
            ),
            (copy["review_evidence"], ""),
        ]
    if group == "limitations":
        return [
            (
                copy["review_when"],
                normalized_text(item.get("when") or item.get("plain")),
            ),
            (
                copy["review_impact"],
                normalized_text(item.get("impact") or item.get("detail") or item.get("plain")),
            ),
            (
                copy["review_fix"],
                normalized_text(item.get("mitigation")),
            ),
        ]
    return [
        (
            copy["review_pattern"],
            normalized_text(item.get("pattern") or item.get("title")),
        ),
        (
            copy["review_why"],
            normalized_text(item.get("why_it_works") or item.get("plain")),
        ),
        (
            copy["review_reuse"],
            normalized_text(item.get("reuse_when") or item.get("copy_when")),
        ),
    ]


def render_review_body(
    item: dict[str, Any],
    group: str,
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    columns = []
    for label, value in review_columns(item, group, copy):
        if label == copy["review_evidence"]:
            value_html = evidence_links(
                item.get("evidence_ids"), evidence_index, copy["source"]
            )
            if not value_html:
                value_html = esc(copy["no_findings"])
        else:
            value_html = esc(value or copy["no_findings"])
        columns.append(
            '<div class="review-column">'
            f'<span>{esc(label)}</span><p>{value_html}</p></div>'
        )
    technical = detail_block(item, copy["open_detail"])
    caution = ""
    if group == "lessons" and normalized_text(item.get("caution")).strip():
        caution = (
            '<p class="review-caution">'
            f'<strong>{esc(copy["watch"])}:</strong> {esc(item.get("caution"))}</p>'
        )
    return (
        '<div class="review-cause-chain">'
        + "".join(columns)
        + "</div>"
        + caution
        + technical
    )


def render_design_review(
    strengths: list[dict[str, Any]],
    limitations: list[dict[str, Any]],
    lessons: list[dict[str, Any]],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    groups = [
        ("strengths", copy["strengths"], strengths),
        ("limitations", copy["limitations"], limitations),
        ("lessons", copy["lessons"], lessons),
    ]
    tab_buttons = []
    js_panels = []
    fallback_groups = []
    for group_index, (group, label, items) in enumerate(groups):
        selected_group = group_index == 0
        tab_buttons.append(
            f'<button type="button" class="review-tab{" is-active" if selected_group else ""}" '
            f'role="tab" aria-selected="{str(selected_group).lower()}" '
            f'data-review-tab="{esc(group)}">{esc(label)}'
            f'<span>{len(items)}</span></button>'
        )
        item_buttons = []
        item_details = []
        fallback_items = []
        for item_index, item in enumerate(items):
            item_id = f"review-{group}-{item_index + 1}"
            selected_item = item_index == 0
            title = normalized_text(item.get("title") or item.get("pattern"))
            item_buttons.append(
                f'<button type="button" class="review-item-button{" is-active" if selected_item else ""}" '
                f'data-review-item="{esc(item_id)}" aria-pressed="{str(selected_item).lower()}">'
                f"{esc(title)}</button>"
            )
            body = render_review_body(item, group, copy, evidence_index)
            item_details.append(
                f'<article class="review-detail{" is-active" if selected_item else ""}" '
                f'id="{esc(item_id)}" data-review-detail="{esc(item_id)}" '
                f'{"hidden" if not selected_item else ""}>'
                f'<h3>{esc(title)}</h3>{body}</article>'
            )
            fallback_items.append(
                f'<details class="review-fallback-item"{" open" if selected_item else ""}>'
                f'<summary>{esc(title)}</summary>{body}</details>'
            )
        js_panels.append(
            f'<div class="review-panel{" is-active" if selected_group else ""}" '
            f'data-review-panel="{esc(group)}">'
            f'<div class="review-item-list">{"".join(item_buttons)}</div>'
            f'<div class="review-detail-stage">{"".join(item_details)}</div>'
            "</div>"
        )
        fallback_groups.append(
            '<section class="review-fallback-group">'
            f'<h3>{esc(label)}</h3>{"".join(fallback_items)}</section>'
        )
    return (
        '<div class="review-workbench">'
        f'<div class="review-tabs" role="tablist">{"".join(tab_buttons)}</div>'
        f'<div class="review-js-panels">{"".join(js_panels)}</div>'
        f'<div class="review-fallback">{"".join(fallback_groups)}</div>'
        "</div>"
    )


def safe_http_url(value: Any) -> str:
    url = normalized_text(value).strip()
    return url if re.match(r"^https?://", url, flags=re.IGNORECASE) else ""


def safe_https_url(value: Any) -> str:
    url = safe_http_url(value)
    if not url:
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if parts.scheme.lower() != "https" or not parts.hostname:
        return ""
    if parts.username or parts.password:
        return ""
    return url


def safe_github_url(value: Any) -> str:
    url = safe_https_url(value)
    if not url:
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if parts.scheme.lower() != "https":
        return ""
    if (parts.hostname or "").lower() not in {"github.com", "www.github.com"}:
        return ""
    if parts.username or parts.password:
        return ""
    if len([part for part in parts.path.split("/") if part]) < 2:
        return ""
    return url


def render_repository_link(meta: dict[str, Any], copy: dict[str, str]) -> str:
    url = safe_github_url(meta.get("repository_url"))
    if not url:
        return ""
    return (
        f'<a class="repository-link" href="{esc(url)}" target="_blank" rel="noreferrer">'
        f'{esc(copy["repository"])}</a>'
    )


def render_alternatives(items: list[dict[str, Any]], copy: dict[str, str], research_status: str) -> str:
    research_dates = sorted(
        {
            normalized_text(item.get("retrieved_at"))
            for item in items
            if normalized_text(item.get("retrieved_at"))
        }
    )
    if research_status == "performed":
        suffix = f" · {esc(research_dates[-1])}" if research_dates else ""
        note = f'<p class="research-note">{esc(copy["research_performed"])}{suffix}</p>'
    else:
        note = f'<p class="research-note">{esc(copy["research_not_performed"])}</p>'
    chunks = []
    for item in items:
        url = safe_https_url(item.get("source_url"))
        source = ""
        name = esc(item.get("name"))
        if url:
            name = (
                f'<a href="{esc(url)}" target="_blank" rel="noreferrer">{name}</a>'
            )
            source = (
                f'<a class="source-link" href="{esc(url)}" target="_blank" rel="noreferrer">'
                f'{esc(item.get("source_label") or url)}</a>'
            )
            if item.get("retrieved_at"):
                source += f'<span>{esc(copy["retrieved"])} {esc(item.get("retrieved_at"))}</span>'
        chunks.append(
            '<article class="alternative">'
            f'<p class="alternative-category">{esc(copy.get(normalized_text(item.get("category")), item.get("category")))}</p>'
            f'<h3>{name}</h3>'
            f'<p><strong>{esc(copy["best_at"])}:</strong> {esc(item.get("best_at"))}</p>'
            f'<p><strong>{esc(copy["tradeoff"])}:</strong> {esc(item.get("tradeoff"))}</p>'
            f'<div class="alternative-source">{source}</div>'
            "</article>"
        )
    if not chunks:
        return note + f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return note + '<div class="alternative-rail">' + "".join(chunks) + "</div>"


def render_conclusion(summary: dict[str, Any], actions: list[Any], copy: dict[str, str]) -> str:
    def list_html(values: Any) -> str:
        return "".join(f"<li>{esc(value)}</li>" for value in text_list(values))

    return (
        f'<p class="verdict">{esc(summary.get("verdict"))}</p>'
        '<div class="fit-split">'
        f'<div><h3>{esc(copy["best_for"])}</h3><ul>{list_html(summary.get("best_for"))}</ul></div>'
        f'<div><h3>{esc(copy["not_for"])}</h3><ul>{list_html(summary.get("not_for"))}</ul></div>'
        "</div>"
        f'<div class="next-actions"><h3>{esc(copy["next_actions"])}</h3>'
        f'<ol>{list_html(actions)}</ol></div>'
    )


def render_evidence(data: dict[str, Any], copy: dict[str, str]) -> str:
    coverage = data["coverage"] if isinstance(data["coverage"], dict) else {}
    metrics = (
        '<dl class="coverage-metrics">'
        f'<div><dt>{esc(copy["coverage"])}</dt><dd>{esc(coverage.get("files_discovered", 0))} {esc(copy["files"])}</dd></div>'
        f'<div><dt>{esc(copy["read"])}</dt><dd>{esc(coverage.get("files_read", coverage.get("files_read_or_sampled", 0)))}</dd></div>'
        f'<div><dt>{esc(copy["skipped"])}</dt><dd>{esc(coverage.get("files_skipped", 0))}</dd></div>'
        "</dl>"
    )
    validation = coverage.get("validation")
    validation = validation if isinstance(validation, dict) else {}
    validation_items = []
    for key in ("static", "browser", "runtime"):
        item = validation.get(key)
        item = item if isinstance(item, dict) else {}
        status = normalized_text(item.get("status") or "not_performed")
        validation_items.append(
            f'<article class="validation-item" data-status="{esc(status)}">'
            f'<p>{esc(copy.get(f"validation_{key}", key))}</p>'
            f'<strong>{esc(copy.get(status, status))}</strong>'
            f'<span>{esc(item.get("note"))}</span>'
            "</article>"
        )
    validation_html = (
        f'<div class="validation-block"><h3>{esc(copy["validation"])}</h3>'
        f'<div class="validation-grid">{"".join(validation_items)}</div></div>'
    )
    limits = text_list(coverage.get("limits"))
    blind_spots = text_list(coverage.get("blind_spots"))
    coverage_notes = (
        '<div class="coverage-notes">'
        f'<div><h3>{esc(copy["limits"])}</h3><ul>{"".join(f"<li>{esc(item)}</li>" for item in limits)}</ul></div>'
        f'<div><h3>{esc(copy["blind_spots"])}</h3><ul>{"".join(f"<li>{esc(item)}</li>" for item in blind_spots)}</ul></div>'
        "</div>"
    )

    evidence_groups: dict[str, dict[str, Any]] = {}
    for position, item in enumerate(object_list(data["evidence"]), start=1):
        evidence_id = normalized_text(item.get("id"))
        claim_type = normalized_text(item.get("claim_type", "unknown"))
        path = normalized_text(item.get("path")).strip()
        line = normalized_text(item.get("line")).strip()
        url = safe_http_url(item.get("url"))
        if url:
            group_key = "external"
            group_label = copy["external_sources"]
        elif "/" in path:
            group_key = path.split("/", 1)[0]
            group_label = f"{group_key}/"
        else:
            group_key = path or "unknown"
            group_label = path or copy["unknown_source"]

        title = normalized_text(item.get("note")).strip()
        if not title:
            title = normalized_text(item.get("heading")).strip()
        if not title:
            title = normalized_text(item.get("excerpt")).strip()
            if len(title) > 84:
                title = title[:83].rstrip() + "…"
        title = title.rstrip("。.!！?？")

        if url:
            source_label = normalized_text(item.get("source_label")).strip() or url
            source_html = (
                f'<a href="{esc(url)}" target="_blank" rel="noreferrer">'
                f"{esc(source_label)}</a>"
            )
        else:
            source_html = f"<code>{esc(path or copy['unknown_source'])}</code>"
        if line:
            source_html += (
                f'<span class="evidence-line">{esc(copy["line_prefix"])}'
                f'{esc(line)}{esc(copy["line_suffix"])}</span>'
            )

        item_html = (
            f'<details class="evidence-item" id="evidence-{esc(evidence_id)}">'
            '<summary>'
            f'<span class="evidence-number">{position:02d}</span>'
            '<span class="evidence-copy">'
            f'<span class="evidence-title">{esc(title)}</span>'
            f'<span class="evidence-source">{source_html}</span>'
            "</span>"
            f'<span class="evidence-kind">{esc(copy.get(claim_type, claim_type))}</span>'
            "</summary>"
            '<div class="evidence-detail">'
            f'<blockquote>{esc(item.get("excerpt"))}</blockquote>'
            "</div>"
            "</details>"
        )
        group = evidence_groups.setdefault(
            group_key,
            {"label": group_label, "items": []},
        )
        group["items"].append(item_html)

    group_chunks = []
    for group_index, group in enumerate(evidence_groups.values(), start=1):
        items = group["items"]
        group_chunks.append(
            f'<details class="evidence-group" data-evidence-group="group-{group_index}">'
            '<summary class="evidence-group-summary">'
            f'<span class="evidence-group-name">{esc(group["label"])}</span>'
            f'<span class="evidence-group-count">{len(items)} {esc(copy["evidence_count"])}</span>'
            '<span class="evidence-group-arrow" aria-hidden="true">›</span>'
            "</summary>"
            f'<div class="evidence-grid">{"".join(items)}</div>'
            "</details>"
        )
    return (
        metrics
        + validation_html
        + coverage_notes
        + '<div class="evidence-list">'
        + "".join(group_chunks)
        + "</div>"
    )


def render(data: dict[str, Any], template: str) -> str:
    language = normalized_text(data["meta"].get("language") or "en")
    copy = labels(language)
    evidence_items = object_list(data["evidence"])
    evidence_index = {
        normalized_text(item.get("id")): position
        for position, item in enumerate(evidence_items, start=1)
    }
    summary_html, problem_html = render_summary(data, copy, evidence_index)
    generated_at = normalized_text(data["meta"].get("generated_at"))
    if not generated_at:
        generated_at = datetime.now().astimezone().isoformat(timespec="seconds")

    replacements = {
        "__LANG__": esc(language),
        "__TITLE__": esc(data["meta"]["title"]),
        "__SKILL_NAME__": esc(data["meta"]["skill_name"]),
        "__GENERATED_AT__": esc(generated_at),
        "__NAV_LABEL__": esc(copy["nav_label"]),
        "__NAV_SHORT_LABEL__": esc(copy["nav_short"]),
        "__SKIP_LABEL__": esc(copy["skip"]),
        "__HEADER_NOTE__": esc(copy["header_note"]),
        "__REPOSITORY_LINK__": render_repository_link(data["meta"], copy),
        "__NAV_COLLAPSE_LABEL__": esc(copy["collapse_nav"]),
        "__NAV_EXPAND_LABEL__": esc(copy["expand_nav"]),
        "__NAV_OPEN_LABEL__": esc(copy["open_nav"]),
        "__NAV_CLOSE_LABEL__": esc(copy["close_nav"]),
        "__FOOTER_NOTE__": esc(copy["footer_note"]),
        "__SUMMARY_LABEL__": esc(copy["summary"]),
        "__INVOCATION_LABEL__": esc(copy["invocation"]),
        "__FIRST_USE_LABEL__": esc(copy["first_use"]),
        "__PROBLEM_LABEL__": esc(copy["problem"]),
        "__TRIGGERS_LABEL__": esc(copy["triggers"]),
        "__WORKFLOW_LABEL__": esc(copy["workflow"]),
        "__COMPONENTS_LABEL__": esc(copy["components"]),
        "__DEPENDENCIES_LABEL__": esc(copy["dependencies"]),
        "__DESIGN_REVIEW_LABEL__": esc(copy["design_review"]),
        "__STRENGTHS_LABEL__": esc(copy["strengths"]),
        "__LIMITATIONS_LABEL__": esc(copy["limitations"]),
        "__LESSONS_LABEL__": esc(copy["lessons"]),
        "__ALTERNATIVES_LABEL__": esc(copy["alternatives"]),
        "__CONCLUSION_LABEL__": esc(copy["conclusion"]),
        "__EVIDENCE_LABEL__": esc(copy["evidence"]),
        "__SUMMARY_HTML__": summary_html,
        "__INVOCATION_HTML__": render_invocation(
            data["invocation"], data["usage_environment"], copy, evidence_index
        ),
        "__FIRST_USE_HTML__": render_first_use(
            data["first_use"], data["usage_environment"], copy, evidence_index
        ),
        "__PROBLEM_HTML__": problem_html,
        "__TRIGGERS_HTML__": render_triggers(
            object_list(data["triggers"]), copy, evidence_index
        ),
        "__WORKFLOW_HTML__": render_workflow(
            object_list(data["workflow"]),
            data["workflow_preview"],
            data.get("scene_explanation"),
            copy,
            evidence_index,
        ),
        "__COMPONENTS_HTML__": render_components(
            object_list(data["components"]), copy, evidence_index
        ),
        "__DEPENDENCIES_HTML__": render_dependencies(
            object_list(data["dependencies"]), copy, evidence_index
        ),
        "__DESIGN_REVIEW_HTML__": render_design_review(
            object_list(data["strengths"]),
            object_list(data["limitations"]),
            object_list(data["lessons"]),
            copy,
            evidence_index,
        ),
        "__STRENGTHS_HTML__": render_annotation_list(
            object_list(data["strengths"]), copy, evidence_index
        ),
        "__LIMITATIONS_HTML__": render_annotation_list(
            object_list(data["limitations"]), copy, evidence_index, "limitation"
        ),
        "__LESSONS_HTML__": render_annotation_list(
            object_list(data["lessons"]), copy, evidence_index, "lesson"
        ),
        "__ALTERNATIVES_HTML__": render_alternatives(
            object_list(data["alternatives"]),
            copy,
            normalized_text(data["meta"].get("research_status")),
        ),
        "__CONCLUSION_HTML__": render_conclusion(
            data["summary"], data["next_actions"], copy
        ),
        "__EVIDENCE_HTML__": render_evidence(data, copy),
    }
    glossary = object_list(data.get("glossary"))
    glossary_scopes = {
        "__SUMMARY_HTML__": "summary",
        "__FIRST_USE_HTML__": "first-use",
        "__PROBLEM_HTML__": "problem",
        "__TRIGGERS_HTML__": "triggers",
        "__WORKFLOW_HTML__": "workflow",
        "__COMPONENTS_HTML__": "components",
        "__DEPENDENCIES_HTML__": "dependencies",
        "__DESIGN_REVIEW_HTML__": "design-review",
        "__ALTERNATIVES_HTML__": "alternatives",
        "__CONCLUSION_HTML__": "conclusion",
    }
    for marker, scope in glossary_scopes.items():
        replacements[marker] = annotate_glossary_fragment(
            replacements[marker],
            glossary,
            scope,
            copy,
        )
    result = template
    for marker, value in replacements.items():
        result = result.replace(marker, value)
    unresolved = sorted(set(re.findall(r"__[A-Z0-9_]+__", result)))
    if unresolved:
        fail(f"unresolved template markers: {', '.join(unresolved)}")
    return "\n".join(line.rstrip() for line in result.splitlines()) + "\n"


def main() -> None:
    args = parse_args()
    report_path = Path(args.report_json)
    try:
        data = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read report JSON: {exc}")
    data = validate_report(data)

    template_path = (
        Path(args.template)
        if args.template
        else Path(__file__).resolve().parent.parent / "assets" / "report-template.html"
    )
    try:
        template = template_path.read_text(encoding="utf-8")
    except OSError as exc:
        fail(f"cannot read template: {exc}")

    output = render(data, template)
    destination = Path(args.output_html)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(output, encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "output": str(destination.resolve()),
                "bytes": len(output.encode("utf-8")),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
