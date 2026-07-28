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
    if not isinstance(data["meta"], dict) or not isinstance(data["summary"], dict):
        fail("meta and summary must be objects")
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
    missing_evidence = sorted(referenced - evidence_ids)
    if missing_evidence:
        fail(f"unknown evidence ids referenced: {', '.join(missing_evidence)}")
    return data


def labels(language: str) -> dict[str, str]:
    if language.lower().startswith("zh"):
        return {
            "nav_label": "报告目录",
            "summary": "先用 30 秒看懂",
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
            "best_for": "适合",
            "not_for": "不适合",
            "next_actions": "接下来可以做",
            "before": "没有它时",
            "after": "使用它后",
            "audience": "适合谁",
            "confidence_label": "置信度",
            "audience_mark": "人",
            "input_mark": "入",
            "output_mark": "出",
            "repository": "查看源码",
            "collapse_nav": "收起目录",
            "expand_nav": "展开目录",
            "source": "证据",
            "open_detail": "查看技术细节",
            "all": "全部",
            "input": "输入",
            "output": "输出",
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
            "files": "个文件",
            "coverage": "检查覆盖",
            "read": "已读取或抽样",
            "skipped": "未读取",
            "blind_spots": "仍然看不到",
            "retrieved": "检索日期",
        }
    return {
        "nav_label": "Report contents",
        "summary": "Understand it in 30 seconds",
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
        "best_for": "Best for",
        "not_for": "Not for",
        "next_actions": "Next actions",
        "before": "Without it",
        "after": "With it",
        "audience": "For whom",
        "confidence_label": "Confidence",
        "audience_mark": "WHO",
        "input_mark": "IN",
        "output_mark": "OUT",
        "repository": "View source",
        "collapse_nav": "Collapse contents",
        "expand_nav": "Expand contents",
        "source": "Evidence",
        "open_detail": "Open technical detail",
        "all": "All",
        "input": "Input",
        "output": "Output",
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
        "files": "files",
        "coverage": "Inspection coverage",
        "read": "read or sampled",
        "skipped": "not read",
        "blind_spots": "What remains unknown",
        "retrieved": "Retrieved",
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

    def fact(mark: str, label: str, value: Any) -> str:
        return (
            '<div class="summary-fact">'
            '<div class="summary-fact-head">'
            f'<span class="summary-mark" aria-hidden="true">{esc(mark)}</span>'
            f"<dt>{esc(label)}</dt>"
            "</div>"
            f"<dd>{esc(value or copy['unknown'])}</dd>"
            "</div>"
        )

    summary_html = (
        '<div class="summary-lead">'
        f'<div class="one-liner">{sentence_html}</div>'
        '<dl class="summary-facts">'
        f'{fact(copy["audience_mark"], copy["audience"], summary.get("audience"))}'
        f'{fact(copy["input_mark"], copy["input"], first_input)}'
        f'{fact(copy["output_mark"], copy["output"], final_output)}'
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
    for item in items:
        optional = bool(item.get("optional"))
        chunks.append(
            '<li class="journey-step">'
            '<div class="journey-marker" aria-hidden="true"></div>'
            f'<h3>{esc(item.get("action"))}</h3>'
            f'<p>{esc(item.get("purpose"))}</p>'
            '<dl class="io-pair">'
            f'<div><dt>{esc(copy["input"])}</dt><dd>{esc(item.get("input"))}</dd></div>'
            f'<div><dt>{esc(copy["output"])}</dt><dd>{esc(item.get("output"))}</dd></div>'
            "</dl>"
            + (f'<p class="optional-note">{esc(copy["optional"])}</p>' if optional else "")
            + f'<div class="item-meta">{evidence_links(item.get("evidence_ids"), evidence_index, copy["source"])}</div>'
            + "</li>"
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
            '<details class="file-group" open>'
            f'<summary><span>{esc(group)}</span><span>{len(children)} {esc(copy["files"])}</span></summary>'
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
        chunks.append(
            f'<article class="dependency" data-dependency-group="{esc(group)}">'
            '<div class="dependency-head">'
            f'<h3>{esc(item.get("name"))}</h3>'
            f'<span>{esc(copy.get(group, group))}</span>'
            "</div>"
            f'<p>{esc(item.get("purpose"))}</p>'
            '<dl class="dependency-notes">'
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


def safe_github_url(value: Any) -> str:
    url = safe_http_url(value)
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
    note = ""
    if research_status != "performed":
        note = f'<p class="research-note">{esc(copy["research_not_performed"])}</p>'
    chunks = []
    for item in items:
        url = safe_http_url(item.get("source_url"))
        source = ""
        if url:
            source = (
                f'<a class="source-link" href="{esc(url)}" target="_blank" rel="noreferrer">'
                f'{esc(item.get("source_label") or url)}</a>'
            )
            if item.get("retrieved_at"):
                source += f'<span>{esc(copy["retrieved"])} {esc(item.get("retrieved_at"))}</span>'
        chunks.append(
            '<article class="alternative">'
            f'<p class="alternative-category">{esc(item.get("category"))}</p>'
            f'<h3>{esc(item.get("name"))}</h3>'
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
    limits = text_list(coverage.get("limits"))
    blind_spots = text_list(coverage.get("blind_spots"))
    coverage_notes = (
        '<div class="coverage-notes">'
        f'<div><h3>{esc(copy["limits"])}</h3><ul>{"".join(f"<li>{esc(item)}</li>" for item in limits)}</ul></div>'
        f'<div><h3>{esc(copy["blind_spots"])}</h3><ul>{"".join(f"<li>{esc(item)}</li>" for item in blind_spots)}</ul></div>'
        "</div>"
    )

    evidence_chunks = []
    for position, item in enumerate(object_list(data["evidence"]), start=1):
        evidence_id = normalized_text(item.get("id"))
        claim_type = normalized_text(item.get("claim_type", "unknown"))
        location = normalized_text(item.get("path"))
        if item.get("line"):
            location += f":{normalized_text(item.get('line'))}"
        url = safe_http_url(item.get("url"))
        source_html = (
            f'<a href="{esc(url)}" target="_blank" rel="noreferrer">{esc(item.get("source_label") or url)}</a>'
            if url
            else f"<code>{esc(location)}</code>"
        )
        evidence_chunks.append(
            f'<details class="evidence-item" id="evidence-{esc(evidence_id)}">'
            f'<summary><span>{position}. {esc(copy.get(claim_type, claim_type))}</span>{source_html}</summary>'
            f'<blockquote>{esc(item.get("excerpt"))}</blockquote>'
            f'<p>{esc(item.get("note"))}</p>'
            "</details>"
        )
    return metrics + coverage_notes + '<div class="evidence-list">' + "".join(evidence_chunks) + "</div>"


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
    return result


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
