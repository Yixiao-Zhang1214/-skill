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
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit


REQUIRED_TOP_LEVEL = {
    "meta",
    "summary",
    "understand",
    "structure",
    "triggers",
    "workflow",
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
        or not isinstance(data["understand"], dict)
        or not isinstance(data["structure"], dict)
    ):
        fail("meta, summary, understand, and structure must be objects")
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
    missing_evidence = sorted(referenced - evidence_ids)
    if missing_evidence:
        fail(f"unknown evidence ids referenced: {', '.join(missing_evidence)}")
    return data


def labels(language: str) -> dict[str, str]:
    if language.lower().startswith("zh"):
        return {
            "nav_label": "报告目录",
            "summary": "先用 30 秒看懂",
            "understand_mode": "看懂",
            "professional_mode": "专业",
            "mode_label": "阅读模式",
            "u_summary": "认识它",
            "u_triggers": "什么时候会用",
            "u_story": "看一次具体任务",
            "u_structure": "它由什么构成",
            "u_lessons": "值得学什么",
            "u_cautions": "使用前注意",
            "u_input": "你给它",
            "u_action": "它会做",
            "u_output": "你得到",
            "u_trigger_hint": "选一句话，看它会不会接手",
            "u_story_hint": "选一个阶段，看输入怎样变成结果",
            "u_structure_hint": "选择真实文件或目录，查看它在这个 Skill 里的作用",
            "u_core": "核心部分",
            "u_supporting": "辅助部分",
            "u_relations": "会和这些部分配合",
            "u_files_inside": "项内容",
            "u_structure_complete": "已展示本次检查发现的完整结构",
            "u_structure_sampled": "只检查了部分文件，结构可能不完整",
            "u_structure_partial": "当前只展示可确认的局部结构",
            "u_structure_unknown": "无法确认结构覆盖范围",
            "u_direct": "照着做就行",
            "u_adapt": "改一改再用",
            "u_caution": "先看清限制",
            "u_when": "为什么这么判断",
            "u_impact": "会带来什么",
            "u_do": "建议怎么做",
            "u_result": "这一步得到",
            "u_request": "这次任务",
            "u_select": "选择",
            "needs_context_trigger": "需要补充信息",
            "problem": "它为什么存在",
            "triggers": "什么时候该用它",
            "workflow": "一次任务怎么走完",
            "components": "它由什么构成",
            "dependencies": "它依赖什么",
            "strengths": "值得肯定的设计",
            "limitations": "边界与风险",
            "lessons": "可以学走什么",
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
        "summary": "Understand it in 30 seconds",
        "understand_mode": "Understand",
        "professional_mode": "Professional",
        "mode_label": "Reading mode",
        "u_summary": "Meet it",
        "u_triggers": "When it steps in",
        "u_story": "See one real task",
        "u_structure": "What it contains",
        "u_lessons": "What is worth learning",
        "u_cautions": "Before using it",
        "u_input": "You provide",
        "u_action": "It does",
        "u_output": "You receive",
        "u_trigger_hint": "Choose a request to see whether it should step in",
        "u_story_hint": "Choose a stage to see how the input becomes the result",
        "u_structure_hint": "Choose a real file or folder to see its role",
        "u_core": "Core",
        "u_supporting": "Supporting",
        "u_relations": "Works with",
        "u_files_inside": "items",
        "u_structure_complete": "This shows the complete structure found during inspection",
        "u_structure_sampled": "Only some files were inspected, so the structure may be incomplete",
        "u_structure_partial": "This shows only the structure that could be confirmed",
        "u_structure_unknown": "Structure coverage could not be confirmed",
        "u_direct": "Copy directly",
        "u_adapt": "Adapt first",
        "u_caution": "Copy with care",
        "u_when": "When it appears",
        "u_impact": "Possible impact",
        "u_do": "What to do",
        "u_result": "This stage produces",
        "u_request": "The task",
        "u_select": "Select",
        "needs_context_trigger": "Needs more context",
        "problem": "Why it exists",
        "triggers": "When it should step in",
        "workflow": "How one task unfolds",
        "components": "What it is made of",
        "dependencies": "What it depends on",
        "strengths": "What is well designed",
        "limitations": "Limits and risks",
        "lessons": "What to learn from it",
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


def indexed_items(items: Any, indexes: Any, limit: int = 3) -> list[dict[str, Any]]:
    collection = object_list(items)
    selected: list[dict[str, Any]] = []
    raw_indexes = indexes if isinstance(indexes, list) else []
    for value in raw_indexes:
        if (
            isinstance(value, int)
            and not isinstance(value, bool)
            and 0 <= value < len(collection)
            and collection[value] not in selected
        ):
            selected.append(collection[value])
        if len(selected) >= limit:
            break
    return selected


def trigger_label(kind: str, copy: dict[str, str]) -> str:
    return {
        "declared": copy["declared_trigger"],
        "inferred": copy["inferred_trigger"],
        "needs_context": copy["needs_context_trigger"],
        "non_trigger": copy["non_trigger"],
    }.get(kind, copy["inferred_trigger"])


def render_understand_summary(data: dict[str, Any], copy: dict[str, str]) -> str:
    understand = data["understand"]
    summary = data["summary"]
    facts = (
        (copy["u_input"], understand.get("input"), "input"),
        (copy["u_action"], understand.get("action"), "action"),
        (copy["u_output"], understand.get("output"), "output"),
    )
    fact_html = "".join(
        f'<div class="u-flow-item" data-flow-kind="{esc(key)}">'
        '<div class="u-flow-head">'
        f'<span class="u-flow-step" aria-hidden="true">{index}</span>'
        f'<span class="u-flow-label">{esc(label)}</span>'
        "</div>"
        f'<p>{esc(value)}</p>'
        f'<span class="u-flow-arrow" aria-hidden="true">{"→" if key != "output" else "✓"}</span>'
        "</div>"
        for index, (label, value, key) in enumerate(facts, start=1)
    )
    fit_items = text_list(summary.get("best_for"))[:3]
    not_fit_items = text_list(summary.get("not_for"))[:3]
    return (
        f'<p class="u-lead">{esc(summary.get("one_liner"))}</p>'
        f'<div class="u-flow" aria-label="{esc(copy["u_summary"])}">{fact_html}</div>'
        '<div class="u-fit-line">'
        f'<div><strong>{esc(copy["best_for"])}</strong><ul>'
        + "".join(f"<li>{esc(item)}</li>" for item in fit_items)
        + "</ul></div>"
        f'<div><strong>{esc(copy["not_for"])}</strong><ul>'
        + "".join(f"<li>{esc(item)}</li>" for item in not_fit_items)
        + "</ul></div></div>"
    )


def render_understand_triggers(
    items: list[dict[str, Any]], copy: dict[str, str]
) -> str:
    choices: list[str] = []
    details: list[str] = []
    for index, item in enumerate(items):
        kind = normalized_text(item.get("kind") or "inferred")
        active = index == 0
        target_id = f"u-trigger-detail-{index}"
        choices.append(
            f'<button type="button" class="u-choice-button{" is-active" if active else ""}" '
            f'data-trigger-choice data-target="{target_id}" '
            f'aria-controls="{target_id}" aria-selected="{"true" if active else "false"}" '
            f'role="option"><span>{esc(item.get("phrase"))}</span>'
            f'<small>{esc(trigger_label(kind, copy))}</small></button>'
        )
        details.append(
            f'<article class="u-choice-detail{" is-active" if active else ""}" '
            f'id="{target_id}" data-trigger-detail data-kind="{esc(kind)}">'
            f'<span class="u-decision">{esc(trigger_label(kind, copy))}</span>'
            f'<blockquote>“{esc(item.get("phrase"))}”</blockquote>'
            f'<p>{esc(item.get("why"))}</p></article>'
        )
    if not choices:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return (
        f'<p class="u-section-hint">{esc(copy["u_trigger_hint"])}</p>'
        '<div class="u-choice-layout">'
        f'<div class="u-choice-list" role="listbox" aria-label="{esc(copy["u_triggers"])}">'
        + "".join(choices)
        + '</div><div class="u-choice-stage">'
        + "".join(details)
        + "</div></div>"
    )


def render_understand_story(data: dict[str, Any], copy: dict[str, str]) -> str:
    understand = data["understand"]
    story = object_list(understand.get("story"))
    tabs: list[str] = []
    details: list[str] = []
    for index, item in enumerate(story):
        active = index == 0
        target_id = f"u-story-detail-{index}"
        tabs.append(
            f'<button type="button" class="u-story-tab{" is-active" if active else ""}" '
            f'data-story-choice data-target="{target_id}" aria-controls="{target_id}" '
            f'aria-selected="{"true" if active else "false"}" role="tab">'
            f'<span>{esc(item.get("title"))}</span></button>'
        )
        details.append(
            f'<article class="u-story-detail{" is-active" if active else ""}" '
            f'id="{target_id}" data-story-detail role="tabpanel">'
            f'<h3>{esc(item.get("title"))}</h3>'
            f'<p>{esc(item.get("plain"))}</p>'
            f'<div class="u-story-result"><strong>{esc(copy["u_result"])}</strong>'
            f'<span>{esc(item.get("result"))}</span></div></article>'
        )
    if not tabs:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return (
        '<div class="u-request">'
        f'<span>{esc(copy["u_request"])}</span>'
        f'<p>“{esc(understand.get("story_request"))}”</p></div>'
        f'<p class="u-section-hint">{esc(copy["u_story_hint"])}</p>'
        '<div class="u-story">'
        f'<div class="u-story-tabs" role="tablist" aria-label="{esc(understand.get("story_title"))}">'
        + "".join(tabs)
        + '</div><div class="u-story-stage">'
        + "".join(details)
        + "</div></div>"
    )


def structure_coverage_note(structure: dict[str, Any], copy: dict[str, str]) -> str:
    completeness = normalized_text(structure.get("completeness") or "unknown")
    return copy.get(f"u_structure_{completeness}", copy["u_structure_unknown"])


def render_structure_detail(
    node: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
    target_id: str,
    active: bool,
) -> str:
    relations = text_list(node.get("relations"))
    relation_html = ""
    if relations:
        relation_html = (
            f'<div class="u-relations"><strong>{esc(copy["u_relations"])}</strong>'
            + "".join(f"<code>{esc(item)}</code>" for item in relations)
            + "</div>"
        )
    importance = copy["u_core"] if bool(node.get("core")) else copy["u_supporting"]
    return (
        f'<article class="u-structure-detail{" is-active" if active else ""}" '
        f'id="{target_id}" data-structure-detail>'
        '<div class="u-structure-detail-head">'
        f'<span class="u-importance">{esc(importance)}</span>'
        f'<code>{esc(node.get("path"))}</code></div>'
        f'<h3>{esc(node.get("name"))}</h3>'
        f'<p>{esc(node.get("role"))}</p>'
        f"{relation_html}"
        f'<div class="item-meta">{evidence_links(node.get("evidence_ids"), evidence_index, copy["source"])}</div>'
        "</article>"
    )


def render_understand_structure(
    data: dict[str, Any],
    copy: dict[str, str],
    evidence_index: dict[str, int],
) -> str:
    structure = data["structure"]
    nodes = object_list(structure.get("nodes"))
    if not nodes:
        nodes = [
            {
                "node_id": f"fallback-{index}",
                "parent_id": "",
                "path": item.get("path"),
                "node_type": "file",
                "kind": item.get("kind", "other"),
                "name": item.get("path"),
                "role": item.get("role"),
                "core": item.get("importance") == "core",
                "child_count": 0,
                "default_expanded": False,
                "relations": [],
                "evidence_ids": item.get("evidence_ids", []),
            }
            for index, item in enumerate(object_list(data["components"]))
        ]
    nodes_by_parent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes:
        nodes_by_parent[normalized_text(node.get("parent_id"))].append(node)
    for values in nodes_by_parent.values():
        values.sort(
            key=lambda item: (
                0 if normalized_text(item.get("node_type")) == "directory" else 1,
                normalized_text(item.get("path")).casefold(),
            )
        )

    default_node_id = normalized_text(structure.get("default_node_id"))
    if default_node_id not in {
        normalized_text(node.get("node_id")) for node in nodes
    }:
        default_node_id = normalized_text(nodes[0].get("node_id"))

    def tree_nodes(parent_id: str, depth: int = 0) -> str:
        chunks: list[str] = []
        for node in nodes_by_parent.get(parent_id, []):
            node_id = normalized_text(node.get("node_id"))
            target_id = f"u-structure-detail-{safe_id(node_id, 'node')}"
            children = nodes_by_parent.get(node_id, [])
            active = node_id == default_node_id
            row = '<div class="u-tree-row">'
            if children:
                group_id = f"u-tree-group-{safe_id(node_id, 'group')}"
                expanded = bool(node.get("default_expanded"))
                row += (
                    f'<button type="button" class="u-tree-toggle" data-tree-toggle '
                    f'aria-controls="{group_id}" aria-expanded="{"true" if expanded else "false"}" '
                    f'aria-label="{esc(copy["u_select"])} {esc(node.get("path"))}">'
                    '<span aria-hidden="true">›</span></button>'
                )
            else:
                row += '<span class="u-tree-spacer" aria-hidden="true"></span>'
            row += (
                f'<button type="button" class="u-tree-choice{" is-active" if active else ""}" '
                f'data-structure-choice data-target="{target_id}" '
                f'aria-controls="{target_id}" aria-selected="{"true" if active else "false"}">'
                f'<span class="u-tree-kind" aria-hidden="true">'
                f'{"▣" if children else "·"}</span>'
                f'<span>{esc(node.get("path").rstrip("/").split("/")[-1])}</span>'
            )
            if children:
                row += (
                    f'<small>{len(children)} {esc(copy["u_files_inside"])}</small>'
                )
            row += "</button></div>"
            child_html = ""
            if children:
                group_id = f"u-tree-group-{safe_id(node_id, 'group')}"
                child_html = (
                    f'<ul id="{group_id}" data-tree-group '
                    f'data-default-expanded="{"true" if bool(node.get("default_expanded")) else "false"}">'
                    f"{tree_nodes(node_id, depth + 1)}</ul>"
                )
            chunks.append(
                f'<li data-depth="{depth}">{row}{child_html}</li>'
            )
        return "".join(chunks)

    details = []
    fallback = []
    for node in nodes:
        node_id = normalized_text(node.get("node_id"))
        target_id = f"u-structure-detail-{safe_id(node_id, 'node')}"
        active = node_id == default_node_id
        details.append(
            render_structure_detail(node, copy, evidence_index, target_id, active)
        )
        importance = copy["u_core"] if bool(node.get("core")) else copy["u_supporting"]
        fallback.append(
            '<details class="u-structure-fallback-item">'
            f'<summary><code>{esc(node.get("path"))}</code><span>{esc(node.get("name"))}</span></summary>'
            f'<p class="u-importance">{esc(importance)}</p>'
            f'<p>{esc(node.get("role"))}</p>'
            f'<div class="item-meta">{evidence_links(node.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</details>"
        )

    coverage_note = structure_coverage_note(structure, copy)
    return (
        f'<p class="u-section-hint">{esc(copy["u_structure_hint"])}</p>'
        f'<p class="u-coverage-note" data-completeness="{esc(structure.get("completeness"))}">'
        f'{esc(coverage_note)}</p>'
        '<div class="u-structure-interactive">'
        '<div class="u-tree-panel">'
        f'<p class="u-tree-root">{esc(structure.get("root_label"))}</p>'
        f'<ul class="u-tree" aria-label="{esc(copy["u_structure"])}">{tree_nodes("")}</ul>'
        '</div><div class="u-structure-stage">'
        + "".join(details)
        + '</div></div><div class="u-structure-fallback">'
        + "".join(fallback)
        + "</div>"
    )


def render_understand_lessons(data: dict[str, Any], copy: dict[str, str]) -> str:
    items = indexed_items(
        data["lessons"], data["understand"].get("lesson_indexes"), 3
    )
    transfer = (
        ("direct", copy["u_direct"]),
        ("adapt", copy["u_adapt"]),
        ("caution", copy["u_caution"]),
    )
    chunks = []
    for index, item in enumerate(items):
        transfer_key, transfer_label = transfer[min(index, len(transfer) - 1)]
        chunks.append(
            f'<article class="u-lesson" data-transfer="{esc(transfer_key)}">'
            f'<span>{esc(transfer_label)}</span>'
            f'<h3>{esc(item.get("title") or item.get("pattern"))}</h3>'
            f'<p>{esc(item.get("plain"))}</p>'
            f'<small><strong>{esc(copy["copy_when"])}</strong> {esc(item.get("copy_when"))}</small>'
            "</article>"
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return '<div class="u-lessons">' + "".join(chunks) + "</div>"


def render_understand_cautions(data: dict[str, Any], copy: dict[str, str]) -> str:
    items = indexed_items(
        data["limitations"], data["understand"].get("limitation_indexes"), 3
    )
    chunks = []
    for index, item in enumerate(items, start=1):
        chunks.append(
            '<article class="u-caution-item">'
            '<div class="u-caution-head">'
            f'<span class="u-caution-index" aria-hidden="true">{index}</span>'
            f'<h3>{esc(item.get("title"))}</h3>'
            "</div>"
            '<div class="u-caution-answer">'
            f'<span>{esc(copy["u_impact"])}</span><p>{esc(item.get("plain"))}</p>'
            "</div>"
            '<div class="u-caution-answer u-caution-action">'
            f'<span>{esc(copy["u_do"])}</span><p>{esc(item.get("mitigation"))}</p>'
            "</div>"
            '<details class="u-caution-proof">'
            f'<summary>{esc(copy["u_when"])}</summary>'
            f'<p>{esc(item.get("detail") or item.get("plain"))}</p>'
            "</details></article>"
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return '<div class="u-cautions">' + "".join(chunks) + "</div>"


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
    chunks = []
    for item in items:
        kind = normalized_text(item.get("kind", "inferred"))
        kind_label = {
            "declared": copy["declared_trigger"],
            "inferred": copy["inferred_trigger"],
            "needs_context": copy["needs_context_trigger"],
            "non_trigger": copy["non_trigger"],
        }.get(kind, copy["inferred_trigger"])
        chunks.append(
            f'<article class="trigger-item" data-kind="{esc(kind)}">'
            f'<span class="trigger-kind">{esc(kind_label)}</span>'
            f'<p class="trigger-phrase">“{esc(item.get("phrase"))}”</p>'
            f'<p>{esc(item.get("why"))}</p>'
            f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            "</article>"
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return '<div class="trigger-list">' + "".join(chunks) + "</div>"


def render_workflow(
    items: list[dict[str, Any]], copy: dict[str, str], evidence_index: dict[str, int]
) -> str:
    chunks = []
    for index, item in enumerate(items, start=1):
        optional = bool(item.get("optional"))
        chunks.append(
            '<li class="journey-step">'
            f'<div class="journey-marker" data-journey-index="{index}" '
            f'aria-hidden="true"><span>{index}</span></div>'
            '<div class="journey-content">'
            f'<h3>{esc(item.get("action"))}</h3>'
            f'<p>{esc(item.get("purpose"))}</p>'
            + (f'<p class="optional-note">{esc(copy["optional"])}</p>' if optional else "")
            + '<details class="journey-detail">'
            + f'<summary>{esc(copy["workflow_details"])}</summary>'
            + '<dl class="io-pair">'
            + f'<div><dt>{esc(copy["input"])}</dt><dd>{esc(item.get("input"))}</dd></div>'
            + f'<div><dt>{esc(copy["output"])}</dt><dd>{esc(item.get("output"))}</dd></div>'
            + "</dl>"
            + f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            + "</details>"
            + "</div></li>"
        )
    if not chunks:
        return f'<p class="empty-note">{esc(copy["no_findings"])}</p>'
    return '<ol class="journey">' + "".join(chunks) + "</ol>"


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
        "__SKIP_LABEL__": esc(copy["skip"]),
        "__HEADER_NOTE__": esc(copy["header_note"]),
        "__REPOSITORY_LINK__": render_repository_link(data["meta"], copy),
        "__NAV_COLLAPSE_LABEL__": esc(copy["collapse_nav"]),
        "__NAV_EXPAND_LABEL__": esc(copy["expand_nav"]),
        "__FOOTER_NOTE__": esc(copy["footer_note"]),
        "__MODE_LABEL__": esc(copy["mode_label"]),
        "__UNDERSTAND_MODE_LABEL__": esc(copy["understand_mode"]),
        "__PROFESSIONAL_MODE_LABEL__": esc(copy["professional_mode"]),
        "__U_SUMMARY_LABEL__": esc(copy["u_summary"]),
        "__U_TRIGGERS_LABEL__": esc(copy["u_triggers"]),
        "__U_STORY_LABEL__": esc(copy["u_story"]),
        "__U_STRUCTURE_LABEL__": esc(copy["u_structure"]),
        "__U_LESSONS_LABEL__": esc(copy["u_lessons"]),
        "__U_CAUTIONS_LABEL__": esc(copy["u_cautions"]),
        "__U_SUMMARY_HTML__": render_understand_summary(data, copy),
        "__U_TRIGGERS_HTML__": render_understand_triggers(
            object_list(data["triggers"]), copy
        ),
        "__U_STORY_HTML__": render_understand_story(data, copy),
        "__U_STRUCTURE_HTML__": render_understand_structure(
            data, copy, evidence_index
        ),
        "__U_LESSONS_HTML__": render_understand_lessons(data, copy),
        "__U_CAUTIONS_HTML__": render_understand_cautions(data, copy),
        "__SUMMARY_LABEL__": esc(copy["summary"]),
        "__PROBLEM_LABEL__": esc(copy["problem"]),
        "__TRIGGERS_LABEL__": esc(copy["triggers"]),
        "__WORKFLOW_LABEL__": esc(copy["workflow"]),
        "__COMPONENTS_LABEL__": esc(copy["components"]),
        "__DEPENDENCIES_LABEL__": esc(copy["dependencies"]),
        "__STRENGTHS_LABEL__": esc(copy["strengths"]),
        "__LIMITATIONS_LABEL__": esc(copy["limitations"]),
        "__LESSONS_LABEL__": esc(copy["lessons"]),
        "__ALTERNATIVES_LABEL__": esc(copy["alternatives"]),
        "__CONCLUSION_LABEL__": esc(copy["conclusion"]),
        "__EVIDENCE_LABEL__": esc(copy["evidence"]),
        "__SUMMARY_HTML__": summary_html,
        "__PROBLEM_HTML__": problem_html,
        "__TRIGGERS_HTML__": render_triggers(
            object_list(data["triggers"]), copy, evidence_index
        ),
        "__WORKFLOW_HTML__": render_workflow(
            object_list(data["workflow"]), copy, evidence_index
        ),
        "__COMPONENTS_HTML__": render_components(
            object_list(data["components"]), copy, evidence_index
        ),
        "__DEPENDENCIES_HTML__": render_dependencies(
            object_list(data["dependencies"]), copy, evidence_index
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
