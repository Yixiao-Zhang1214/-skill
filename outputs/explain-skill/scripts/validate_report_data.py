#!/usr/bin/env python3
"""Validate the content quality and evidence integrity of report JSON."""

from __future__ import annotations

import argparse
import json
import re
import sys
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
TRIGGER_KINDS = {"declared", "inferred", "needs_context", "non_trigger"}
CLAIM_TYPES = {"observed", "inferred", "researched", "unknown"}
STRUCTURE_COMPLETENESS = {"complete", "sampled", "partial", "unknown"}
STRUCTURE_NODE_TYPES = {"file", "directory"}
STRUCTURE_KINDS = {
    "instruction",
    "script",
    "reference",
    "asset",
    "metadata",
    "other",
}
RESEARCH_PERFORMED = {"performed", "complete", "completed", "researched"}
ALTERNATIVE_CATEGORIES = {"direct", "competitor", "substitute", "adjacent"}
VALIDATION_STATUSES = {"passed", "partial", "failed", "not_performed"}
FIRST_USE_STATUSES = {"ready", "needs_setup", "incomplete", "unknown"}
COMPATIBILITY_STATUSES = {"direct", "adaptation_needed", "unknown"}
INVOCATION_BASES = {"documented", "derived"}
SUBSKILL_RELATIONSHIPS = {"direct", "automatic", "unknown"}
WORKFLOW_PREVIEW_MODES = {"static", "partial", "executed", "explanation_only"}
WORKFLOW_EXAMPLE_SOURCES = {"bundled", "declared", "generated", "none"}
WORKFLOW_EXAMPLE_STATUSES = {"simulated", "blocked", "executed", "explained"}
SCENE_TYPES = {
    "collaboration_chat",
    "sequential_pipeline",
    "review_editorial",
    "evidence_board",
    "guided_interview",
    "monitoring_room",
}
SCENE_PROVENANCE = {"inferred", "partial", "executed"}
SCENE_EVENT_STATES = {
    "planned",
    "completed",
    "blocked",
    "needs_authorization",
}
SCENE_ACTOR_REQUIRED = {
    "collaboration_chat",
    "review_editorial",
    "guided_interview",
}
FIRST_USE_STEP_KINDS = {
    "environment",
    "install",
    "prepare",
    "authorize",
    "start",
}
HTML_RE = re.compile(r"<\s*/?\s*[A-Za-z][^>]*>")
EVIDENCE_ID_RE = re.compile(r"[A-Za-z0-9_-]+")
VAGUE_PRAISE_RE = re.compile(
    r"\b(powerful|robust|seamless|revolutionary|next-generation|world-class)\b",
    re.IGNORECASE,
)
ABSOLUTE_PATH_RE = re.compile(
    r"(?:^|\s)(?:/(?:Users|home|private|var|tmp|etc)/\S+|[A-Za-z]:\\\S+)"
)
SECRET_VALUE_RE = re.compile(
    r"(?:\bsk-[A-Za-z0-9_-]{16,}\b|"
    r"\b(?:api[_-]?key|token|secret|password)\s*[:=]\s*\S{8,})",
    re.IGNORECASE,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check a normalized Skill report before rendering HTML."
    )
    parser.add_argument("report_json")
    parser.add_argument(
        "--target-root",
        help="Optional analyzed Skill root for checking local evidence paths and lines.",
    )
    parser.add_argument("--json", action="store_true", dest="json_output")
    return parser.parse_args()


def text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def objects(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def all_strings(value: Any, path: str = "") -> Iterable[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from all_strings(item, f"{path}[{index}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from all_strings(item, f"{path}.{key}" if path else key)


def add_missing(
    errors: list[str], item: dict[str, Any], fields: Iterable[str], path: str
) -> None:
    for field in fields:
        if not text(item.get(field)):
            errors.append(f"{path}.{field} must be a non-empty string")


def is_safe_https_url(value: Any) -> bool:
    url = text(value)
    if not url:
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return bool(
        parts.scheme.lower() == "https"
        and parts.hostname
        and not parts.username
        and not parts.password
    )


def validate_invocation_phrase(
    item: dict[str, Any],
    path: str,
    errors: list[str],
    warnings: list[str],
) -> tuple[str, list[str]]:
    add_missing(errors, item, ("phrase", "basis"), path)
    phrase = text(item.get("phrase"))
    basis = text(item.get("basis")).lower()
    if basis not in INVOCATION_BASES:
        errors.append(f"{path}.basis must be one of {sorted(INVOCATION_BASES)}")
    evidence_ids = strings(item.get("evidence_ids"))
    if not isinstance(item.get("evidence_ids"), list):
        errors.append(f"{path}.evidence_ids must be an array")
    elif not evidence_ids:
        errors.append(f"{path}.evidence_ids must cite at least one source")
    if ABSOLUTE_PATH_RE.search(phrase):
        errors.append(f"{path}.phrase contains an absolute local path")
    if SECRET_VALUE_RE.search(phrase):
        errors.append(f"{path}.phrase contains a possible sensitive value")
    if len(phrase) > 240:
        warnings.append(f"{path}.phrase is long; keep one invocation focused")
    return phrase.casefold(), evidence_ids


def validate_local_evidence(
    item: dict[str, Any],
    path: str,
    root: Path | None,
    errors: list[str],
    warnings: list[str],
) -> None:
    relative = text(item.get("path"))
    if not relative:
        warnings.append(f"{path} has no local path")
        return
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        errors.append(f"{path}.path must stay relative to the Skill root")
        return
    if root is None:
        return
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        errors.append(f"{path}.path escapes the Skill root")
        return
    if not resolved.is_file():
        errors.append(f"{path}.path does not exist: {relative}")
        return
    line = item.get("line")
    if line in (None, ""):
        return
    if not isinstance(line, int) or line < 1:
        errors.append(f"{path}.line must be a positive integer")
        return
    try:
        line_count = len(
            resolved.read_text(encoding="utf-8", errors="replace").splitlines()
        )
    except OSError as exc:
        warnings.append(f"{path}.path could not be read: {exc}")
        return
    if line > max(1, line_count):
        errors.append(f"{path}.line {line} exceeds {relative} line count {line_count}")


def validate(data: Any, root: Path | None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return {
            "ok": False,
            "errors": ["report JSON must be an object"],
            "warnings": [],
            "counts": {},
        }

    missing = sorted(REQUIRED_TOP_LEVEL - set(data))
    if missing:
        errors.append(f"missing top-level fields: {', '.join(missing)}")

    meta = data.get("meta")
    summary = data.get("summary")
    if not isinstance(meta, dict):
        errors.append("meta must be an object")
        meta = {}
    if not isinstance(summary, dict):
        errors.append("summary must be an object")
        summary = {}
    first_use = data.get("first_use")
    usage_environment = data.get("usage_environment")
    invocation = data.get("invocation")
    workflow_preview = data.get("workflow_preview")
    structure = data.get("structure")
    if not isinstance(usage_environment, dict):
        errors.append("usage_environment must be an object")
        usage_environment = {}
    if not isinstance(first_use, dict):
        errors.append("first_use must be an object")
        first_use = {}
    if not isinstance(invocation, dict):
        errors.append("invocation must be an object")
        invocation = {}
    if not isinstance(workflow_preview, dict):
        errors.append("workflow_preview must be an object")
        workflow_preview = {}
    if not isinstance(structure, dict):
        errors.append("structure must be an object")
        structure = {}

    add_missing(
        errors,
        meta,
        ("title", "skill_name", "generated_at", "language", "confidence", "research_status"),
        "meta",
    )
    add_missing(
        errors,
        summary,
        ("one_liner", "audience", "problem", "verdict"),
        "summary",
    )
    for field in ("best_for", "not_for"):
        values = strings(summary.get(field))
        if len(values) < 1:
            errors.append(f"summary.{field} needs at least one item")
        elif len(values) > 4:
            warnings.append(f"summary.{field} is long; prefer two or three items")

    current_host = usage_environment.get("current_host")
    if not isinstance(current_host, dict):
        errors.append("usage_environment.current_host must be an object")
        current_host = {}
    add_missing(
        errors,
        current_host,
        ("id", "label", "source"),
        "usage_environment.current_host",
    )
    declared_platforms = objects(usage_environment.get("declared_platforms"))
    if not isinstance(usage_environment.get("declared_platforms"), list):
        errors.append("usage_environment.declared_platforms must be an array")
    for index, item in enumerate(declared_platforms):
        add_missing(
            errors,
            item,
            ("id", "label"),
            f"usage_environment.declared_platforms[{index}]",
        )
        if not isinstance(item.get("evidence_ids"), list):
            errors.append(
                f"usage_environment.declared_platforms[{index}].evidence_ids must be an array"
            )

    compatibility = usage_environment.get("compatibility")
    if not isinstance(compatibility, dict):
        errors.append("usage_environment.compatibility must be an object")
        compatibility = {}
    add_missing(
        errors,
        compatibility,
        ("status", "summary"),
        "usage_environment.compatibility",
    )
    compatibility_status = text(compatibility.get("status")).lower()
    if compatibility_status not in COMPATIBILITY_STATUSES:
        errors.append(
            "usage_environment.compatibility.status must be one of "
            f"{sorted(COMPATIBILITY_STATUSES)}"
        )
    compatibility_reasons = objects(compatibility.get("reasons"))
    if not isinstance(compatibility.get("reasons"), list):
        errors.append("usage_environment.compatibility.reasons must be an array")
    elif not compatibility_reasons:
        errors.append("usage_environment.compatibility.reasons needs at least one item")
    for index, item in enumerate(compatibility_reasons):
        path = f"usage_environment.compatibility.reasons[{index}]"
        add_missing(errors, item, ("plain",), path)
        if not isinstance(item.get("technical"), str):
            errors.append(f"{path}.technical must be a string")
        if not isinstance(item.get("evidence_ids"), list):
            errors.append(f"{path}.evidence_ids must be an array")
    if compatibility_status == "direct":
        support_evidence = set(strings(compatibility.get("evidence_ids")))
        for item in declared_platforms:
            if text(item.get("id")).casefold() == text(current_host.get("id")).casefold():
                support_evidence.update(strings(item.get("evidence_ids")))
        if not support_evidence:
            errors.append(
                "direct compatibility needs evidence that the current host is supported"
            )

    add_missing(errors, invocation, ("status", "note"), "invocation")
    invocation_status = text(invocation.get("status")).lower()
    if invocation_status not in COMPATIBILITY_STATUSES:
        errors.append(
            f"invocation.status must be one of {sorted(COMPATIBILITY_STATUSES)}"
        )
    if (
        invocation_status in COMPATIBILITY_STATUSES
        and compatibility_status in COMPATIBILITY_STATUSES
        and invocation_status != compatibility_status
    ):
        errors.append(
            "invocation.status must match usage_environment.compatibility.status"
        )

    invocation_evidence_ids: set[str] = set()
    invocation_phrases: set[str] = set()
    primary = invocation.get("primary")
    if invocation_status == "unknown":
        if primary is not None:
            errors.append("invocation.primary must be null when status is unknown")
    elif not isinstance(primary, dict):
        errors.append(
            "invocation.primary must be an object when status is direct or adaptation_needed"
        )
    else:
        folded, ids = validate_invocation_phrase(
            primary, "invocation.primary", errors, warnings
        )
        if folded:
            invocation_phrases.add(folded)
        invocation_evidence_ids.update(ids)

    alternatives_value = invocation.get("alternatives")
    alternatives = objects(alternatives_value)
    if not isinstance(alternatives_value, list):
        errors.append("invocation.alternatives must be an array")
    elif len(alternatives) != len(alternatives_value):
        errors.append("invocation.alternatives must contain only objects")
    if len(alternatives) > 3:
        errors.append("invocation.alternatives must contain at most three phrases")
    if invocation_status == "unknown" and alternatives:
        errors.append("invocation.alternatives must be empty when status is unknown")
    for index, item in enumerate(alternatives):
        path = f"invocation.alternatives[{index}]"
        folded, ids = validate_invocation_phrase(item, path, errors, warnings)
        if folded in invocation_phrases:
            errors.append(f"{path}.phrase duplicates another invocation phrase")
        if folded:
            invocation_phrases.add(folded)
        invocation_evidence_ids.update(ids)

    subskills_value = invocation.get("subskills")
    subskills = objects(subskills_value)
    if not isinstance(subskills_value, list):
        errors.append("invocation.subskills must be an array")
    elif len(subskills) != len(subskills_value):
        errors.append("invocation.subskills must contain only objects")
    if len(subskills) > 12:
        warnings.append("invocation.subskills is long; keep the default list compact")
    subskill_names: set[str] = set()
    for index, item in enumerate(subskills):
        path = f"invocation.subskills[{index}]"
        add_missing(errors, item, ("name", "relationship", "timing", "note"), path)
        name = text(item.get("name")).casefold()
        if name in subskill_names:
            errors.append(f"{path}.name duplicates another subskill")
        if name:
            subskill_names.add(name)
        relationship = text(item.get("relationship")).lower()
        if relationship not in SUBSKILL_RELATIONSHIPS:
            errors.append(
                f"{path}.relationship must be one of {sorted(SUBSKILL_RELATIONSHIPS)}"
            )
        if not isinstance(item.get("phrase"), str):
            errors.append(f"{path}.phrase must be a string")
            phrase = ""
        else:
            phrase = text(item.get("phrase"))
        if relationship == "direct" and not phrase:
            errors.append(f"{path}.phrase must be non-empty for a direct subskill")
        if relationship in {"automatic", "unknown"} and phrase:
            errors.append(f"{path}.phrase must be empty for an {relationship} subskill")
        if phrase:
            if ABSOLUTE_PATH_RE.search(phrase):
                errors.append(f"{path}.phrase contains an absolute local path")
            if SECRET_VALUE_RE.search(phrase):
                errors.append(f"{path}.phrase contains a possible sensitive value")
        ids = strings(item.get("evidence_ids"))
        if not isinstance(item.get("evidence_ids"), list):
            errors.append(f"{path}.evidence_ids must be an array")
        elif not ids:
            errors.append(f"{path}.evidence_ids must cite at least one source")
        invocation_evidence_ids.update(ids)

    add_missing(errors, first_use, ("status", "status_text"), "first_use")
    first_use_status = text(first_use.get("status")).lower()
    if first_use_status not in FIRST_USE_STATUSES:
        errors.append(
            f"first_use.status must be one of {sorted(FIRST_USE_STATUSES)}"
        )
    first_use_steps = objects(first_use.get("steps"))
    if not isinstance(first_use.get("steps"), list):
        errors.append("first_use.steps must be an array")
    elif not 1 <= len(first_use_steps) <= 5:
        errors.append("first_use.steps must contain one to five ordered steps")
    for index, item in enumerate(first_use_steps):
        path = f"first_use.steps[{index}]"
        add_missing(errors, item, ("title", "action", "kind"), path)
        kind = text(item.get("kind")).lower()
        if kind not in FIRST_USE_STEP_KINDS:
            errors.append(
                f"{path}.kind must be one of {sorted(FIRST_USE_STEP_KINDS)}"
            )
        if not isinstance(item.get("required"), bool):
            errors.append(f"{path}.required must be a boolean")
        if not isinstance(item.get("evidence_ids"), list):
            errors.append(f"{path}.evidence_ids must be an array")
        elif not strings(item.get("evidence_ids")):
            errors.append(f"{path}.evidence_ids must cite at least one source")
    if not isinstance(first_use.get("first_prompt"), str):
        errors.append("first_use.first_prompt must be a string")
    if not isinstance(first_use.get("unknowns"), list):
        errors.append("first_use.unknowns must be an array")
    if not isinstance(first_use.get("install_documented"), bool):
        errors.append("first_use.install_documented must be a boolean")
    author_installation = objects(first_use.get("author_installation"))
    if not isinstance(first_use.get("author_installation"), list):
        errors.append("first_use.author_installation must be an array")
    for index, item in enumerate(author_installation):
        path = f"first_use.author_installation[{index}]"
        add_missing(errors, item, ("platform", "title", "action"), path)
        if not isinstance(item.get("command"), str):
            errors.append(f"{path}.command must be a string")
        if not isinstance(item.get("evidence_ids"), list):
            errors.append(f"{path}.evidence_ids must be an array")
        elif not strings(item.get("evidence_ids")):
            errors.append(f"{path}.evidence_ids must cite at least one source")
    if first_use.get("install_documented") is True and not author_installation:
        errors.append(
            "first_use.author_installation cannot be empty when installation is documented"
        )
    if first_use.get("install_documented") is False and author_installation:
        errors.append(
            "first_use.install_documented must be true when author installation items exist"
        )

    confidence = text(meta.get("confidence") or "unknown").lower()
    if confidence not in CONFIDENCE_VALUES:
        errors.append(f"meta.confidence must be one of {sorted(CONFIDENCE_VALUES)}")
    repository_url = text(meta.get("repository_url"))
    if repository_url:
        try:
            repository_parts = urlsplit(repository_url)
        except ValueError:
            repository_parts = None
        if (
            repository_parts is None
            or repository_parts.scheme.lower() != "https"
            or (repository_parts.hostname or "").lower()
            not in {"github.com", "www.github.com"}
            or repository_parts.username
            or repository_parts.password
            or len(
                [part for part in repository_parts.path.split("/") if part]
            )
            < 2
        ):
            errors.append(
                "meta.repository_url must be an https://github.com/ URL"
            )

    coverage = data.get("coverage")
    if not isinstance(coverage, dict):
        errors.append("coverage must be an object")
        coverage = {}
    for field in ("files_discovered", "files_read", "files_skipped", "bytes_read"):
        value = coverage.get(field)
        if not isinstance(value, int) or value < 0:
            errors.append(f"coverage.{field} must be a non-negative integer")
    for field in ("limits", "blind_spots"):
        if not isinstance(coverage.get(field), list):
            errors.append(f"coverage.{field} must be an array")
    validation = coverage.get("validation")
    if not isinstance(validation, dict):
        errors.append("coverage.validation must be an object")
        validation = {}
    for key in ("static", "browser", "runtime"):
        item = validation.get(key)
        path = f"coverage.validation.{key}"
        if not isinstance(item, dict):
            errors.append(f"{path} must be an object")
            continue
        status = text(item.get("status")).lower()
        if status not in VALIDATION_STATUSES:
            errors.append(
                f"{path}.status must be one of {sorted(VALIDATION_STATUSES)}"
            )
        if not text(item.get("note")):
            errors.append(f"{path}.note must be a non-empty string")

    collection_names = (
        "triggers",
        "workflow",
        "components",
        "dependencies",
        "strengths",
        "limitations",
        "lessons",
        "alternatives",
        "evidence",
    )
    collections: dict[str, list[dict[str, Any]]] = {}
    for name in collection_names:
        value = data.get(name)
        if not isinstance(value, list):
            errors.append(f"{name} must be an array")
        collections[name] = objects(value)

    next_actions = strings(data.get("next_actions"))
    if not isinstance(data.get("next_actions"), list):
        errors.append("next_actions must be an array")
    elif not 1 <= len(next_actions) <= 4:
        warnings.append("next_actions should normally contain one to four actions")

    triggers = collections["triggers"]
    if not 3 <= len(triggers) <= 6:
        warnings.append("triggers should normally contain three to six examples")
    trigger_phrases: set[str] = set()
    trigger_kinds: set[str] = set()
    for index, item in enumerate(triggers):
        path = f"triggers[{index}]"
        add_missing(errors, item, ("phrase", "why"), path)
        phrase = text(item.get("phrase")).casefold()
        if phrase in trigger_phrases:
            errors.append(f"{path}.phrase duplicates another trigger")
        trigger_phrases.add(phrase)
        kind = text(item.get("kind")).lower()
        if kind not in TRIGGER_KINDS:
            errors.append(f"{path}.kind must be one of {sorted(TRIGGER_KINDS)}")
        trigger_kinds.add(kind)
    if triggers and "non_trigger" not in trigger_kinds:
        warnings.append("triggers should include at least one non_trigger example")
    if triggers and "needs_context" not in trigger_kinds:
        warnings.append("triggers should include at least one needs_context example")

    workflow = collections["workflow"]
    if not 3 <= len(workflow) <= 8:
        warnings.append("workflow should normally contain three to eight actions")
    for index, item in enumerate(workflow):
        path = f"workflow[{index}]"
        add_missing(errors, item, ("action", "purpose", "input", "output"), path)
        if "id" in item and not text(item.get("id")):
            errors.append(f"{path}.id must be a non-empty string when present")
        if "optional" not in item or not isinstance(item.get("optional"), bool):
            errors.append(f"{path}.optional must be a boolean")

    add_missing(
        errors,
        workflow_preview,
        ("mode", "label", "example_source", "scenario"),
        "workflow_preview",
    )
    preview_mode = text(workflow_preview.get("mode")).lower()
    if preview_mode not in WORKFLOW_PREVIEW_MODES:
        errors.append(
            f"workflow_preview.mode must be one of {sorted(WORKFLOW_PREVIEW_MODES)}"
        )
    preview_source = text(workflow_preview.get("example_source")).lower()
    if preview_source not in WORKFLOW_EXAMPLE_SOURCES:
        errors.append(
            "workflow_preview.example_source must be one of "
            f"{sorted(WORKFLOW_EXAMPLE_SOURCES)}"
        )
    preview_steps = objects(workflow_preview.get("steps"))
    if not isinstance(workflow_preview.get("steps"), list):
        errors.append("workflow_preview.steps must be an array")
    elif len(preview_steps) != len(workflow):
        errors.append("workflow_preview.steps must align one-to-one with workflow")
    workflow_ids = {
        text(item.get("id") or f"step-{index + 1}")
        for index, item in enumerate(workflow)
    }
    preview_ids: set[str] = set()
    for index, item in enumerate(preview_steps):
        path = f"workflow_preview.steps[{index}]"
        add_missing(errors, item, ("workflow_step_id", "explanation"), path)
        step_id = text(item.get("workflow_step_id"))
        if step_id in preview_ids:
            errors.append(f"{path}.workflow_step_id duplicates {step_id}")
        preview_ids.add(step_id)
        if step_id and step_id not in workflow_ids:
            errors.append(f"{path}.workflow_step_id does not match workflow")
        example = item.get("example")
        if not isinstance(example, dict):
            errors.append(f"{path}.example must be an object")
            continue
        if not isinstance(example.get("user_input"), str):
            errors.append(f"{path}.example.user_input must be a string")
        if not isinstance(example.get("skill_action"), str):
            errors.append(f"{path}.example.skill_action must be a string")
        if not isinstance(example.get("result"), str):
            errors.append(f"{path}.example.result must be a string")
        example_status = text(example.get("status")).lower()
        if example_status not in WORKFLOW_EXAMPLE_STATUSES:
            errors.append(
                f"{path}.example.status must be one of "
                f"{sorted(WORKFLOW_EXAMPLE_STATUSES)}"
            )
        if preview_mode == "executed" and example_status != "executed":
            errors.append(
                f"{path}.example.status must be executed for an executed preview"
            )
        if preview_mode != "executed" and example_status == "executed":
            errors.append(
                f"{path}.example.status cannot claim execution in {preview_mode} mode"
            )
    if preview_ids and preview_ids != workflow_ids:
        errors.append("workflow_preview.steps must cover every workflow step exactly once")
    runtime_validation = (
        validation.get("runtime") if isinstance(validation.get("runtime"), dict) else {}
    )
    if preview_mode == "executed" and text(runtime_validation.get("status")).lower() not in {
        "passed",
        "partial",
    }:
        errors.append(
            "executed workflow previews require passed or partial runtime validation"
        )

    scene_value = data.get("scene_explanation")
    scene: dict[str, Any] = {}
    scene_actors: list[dict[str, Any]] = []
    scene_events: list[dict[str, Any]] = []
    scene_artifacts: list[dict[str, Any]] = []
    scene_evidence_ids: set[str] = set()
    if scene_value is not None:
        if not isinstance(scene_value, dict):
            errors.append("scene_explanation must be an object or null")
        else:
            scene = scene_value
            add_missing(
                errors,
                scene,
                ("type", "provenance", "title", "summary", "fit_reason"),
                "scene_explanation",
            )
            scene_type = text(scene.get("type")).lower()
            if scene_type not in SCENE_TYPES:
                errors.append(
                    "scene_explanation.type must be one of "
                    f"{sorted(SCENE_TYPES)}"
                )
            provenance = text(scene.get("provenance")).lower()
            if provenance not in SCENE_PROVENANCE:
                errors.append(
                    "scene_explanation.provenance must be one of "
                    f"{sorted(SCENE_PROVENANCE)}"
                )
            runtime_status = text(runtime_validation.get("status")).lower()
            if provenance == "executed" and runtime_status not in {"passed", "partial"}:
                errors.append(
                    "executed scene explanations require passed or partial runtime validation"
                )
            if provenance == "partial" and runtime_status != "partial":
                errors.append(
                    "partial scene explanations require partial runtime validation"
                )

            if not isinstance(scene.get("actors"), list):
                errors.append("scene_explanation.actors must be an array")
            scene_actors = objects(scene.get("actors"))
            if scene_type in SCENE_ACTOR_REQUIRED and not scene_actors:
                errors.append(
                    f"scene_explanation.actors cannot be empty for {scene_type}"
                )
            actor_ids: set[str] = set()
            for index, actor in enumerate(scene_actors):
                path = f"scene_explanation.actors[{index}]"
                add_missing(
                    errors,
                    actor,
                    ("id", "plain_name", "responsibility"),
                    path,
                )
                actor_id = text(actor.get("id"))
                if actor_id and not EVIDENCE_ID_RE.fullmatch(actor_id):
                    errors.append(f"{path}.id contains unsupported characters")
                elif actor_id in actor_ids:
                    errors.append(f"{path}.id duplicates {actor_id}")
                actor_ids.add(actor_id)
                if not isinstance(actor.get("technical_name"), str):
                    errors.append(f"{path}.technical_name must be a string")
                explain_name = actor.get("explain_technical_name", False)
                if not isinstance(explain_name, bool):
                    errors.append(
                        f"{path}.explain_technical_name must be a boolean"
                    )
                elif explain_name and not text(actor.get("technical_name")):
                    errors.append(
                        f"{path} needs a non-empty technical_name when "
                        "explain_technical_name is true"
                    )
                actor_evidence = strings(actor.get("evidence_ids"))
                if not isinstance(actor.get("evidence_ids"), list):
                    errors.append(f"{path}.evidence_ids must be an array")
                elif not actor_evidence:
                    errors.append(f"{path}.evidence_ids must cite at least one source")
                scene_evidence_ids.update(actor_evidence)

            if not isinstance(scene.get("events"), list):
                errors.append("scene_explanation.events must be an array")
            scene_events = objects(scene.get("events"))
            if not 1 <= len(scene_events) <= 12:
                errors.append("scene_explanation.events must contain one to twelve events")
            event_indexes: list[int] = []
            for index, event in enumerate(scene_events):
                path = f"scene_explanation.events[{index}]"
                add_missing(
                    errors,
                    event,
                    ("plain_action", "input", "output", "state"),
                    path,
                )
                event_index = event.get("index")
                if (
                    not isinstance(event_index, int)
                    or isinstance(event_index, bool)
                    or event_index < 1
                ):
                    errors.append(f"{path}.index must be a positive integer")
                else:
                    event_indexes.append(event_index)
                actor_id = text(event.get("actor_id"))
                if actor_id and actor_id not in actor_ids:
                    errors.append(f"{path}.actor_id references unknown actor {actor_id}")
                if scene_type in SCENE_ACTOR_REQUIRED and not actor_id:
                    errors.append(f"{path}.actor_id is required for {scene_type}")
                if not isinstance(event.get("technical_action"), str):
                    errors.append(f"{path}.technical_action must be a string")
                explain_action = event.get("explain_technical_action", False)
                if not isinstance(explain_action, bool):
                    errors.append(
                        f"{path}.explain_technical_action must be a boolean"
                    )
                elif explain_action and not text(event.get("technical_action")):
                    errors.append(
                        f"{path} needs a non-empty technical_action when "
                        "explain_technical_action is true"
                    )
                state = text(event.get("state")).lower()
                if state not in SCENE_EVENT_STATES:
                    errors.append(
                        f"{path}.state must be one of {sorted(SCENE_EVENT_STATES)}"
                    )
                event_evidence = strings(event.get("evidence_ids"))
                if not isinstance(event.get("evidence_ids"), list):
                    errors.append(f"{path}.evidence_ids must be an array")
                elif not event_evidence:
                    errors.append(f"{path}.evidence_ids must cite at least one source")
                scene_evidence_ids.update(event_evidence)
            if event_indexes and event_indexes != list(
                range(1, len(scene_events) + 1)
            ):
                errors.append(
                    "scene_explanation.events indexes must be continuous from one"
                )

            if not isinstance(scene.get("artifacts"), list):
                errors.append("scene_explanation.artifacts must be an array")
            scene_artifacts = objects(scene.get("artifacts"))
            for index, artifact in enumerate(scene_artifacts):
                path = f"scene_explanation.artifacts[{index}]"
                add_missing(errors, artifact, ("name", "role"), path)
                artifact_evidence = strings(artifact.get("evidence_ids"))
                if not isinstance(artifact.get("evidence_ids"), list):
                    errors.append(f"{path}.evidence_ids must be an array")
                elif not artifact_evidence:
                    errors.append(f"{path}.evidence_ids must cite at least one source")
                scene_evidence_ids.update(artifact_evidence)
            if len(scene_evidence_ids) < 2:
                errors.append(
                    "scene_explanation needs at least two distinct evidence references"
                )

    glossary_value = data.get("glossary", [])
    if not isinstance(glossary_value, list):
        errors.append("glossary must be an array")
    glossary = objects(glossary_value)
    if isinstance(glossary_value, list) and len(glossary) != len(glossary_value):
        errors.append("glossary must contain only objects")
    glossary_evidence_ids: set[str] = set()
    glossary_ids: set[str] = set()
    glossary_spellings: dict[str, str] = {}
    if len(glossary) > 20:
        errors.append("glossary must contain at most twenty terms")
    elif glossary and len(glossary) < 5:
        warnings.append("glossary is short; keep it only if few terms need explanation")
    elif len(glossary) > 12:
        warnings.append("glossary is long; prefer five to twelve high-value terms")
    for index, item in enumerate(glossary):
        path = f"glossary[{index}]"
        add_missing(errors, item, ("id", "term", "plain_explanation"), path)
        term_id = text(item.get("id"))
        if term_id and not EVIDENCE_ID_RE.fullmatch(term_id):
            errors.append(f"{path}.id contains unsupported characters")
        elif term_id in glossary_ids:
            errors.append(f"{path}.id duplicates {term_id}")
        glossary_ids.add(term_id)

        term = text(item.get("term"))
        if len(term) > 60:
            errors.append(f"{path}.term must contain at most 60 characters")
        explanation = text(item.get("plain_explanation"))
        if len(explanation) > 220:
            errors.append(
                f"{path}.plain_explanation must contain at most 220 characters"
            )
        context_explanation = item.get("context_explanation")
        if not isinstance(context_explanation, str):
            errors.append(f"{path}.context_explanation must be a string")
            context_text = ""
        else:
            context_text = text(context_explanation)
            if len(context_text) > 220:
                errors.append(
                    f"{path}.context_explanation must contain at most 220 characters"
                )

        aliases_value = item.get("aliases")
        if not isinstance(aliases_value, list):
            errors.append(f"{path}.aliases must be an array")
        aliases = strings(aliases_value)
        if isinstance(aliases_value, list) and len(aliases) != len(aliases_value):
            errors.append(f"{path}.aliases must contain only non-empty strings")
        spellings = [term, *aliases]
        local_spellings: set[str] = set()
        for spelling in spellings:
            folded = spelling.casefold()
            if not folded:
                continue
            if len(spelling) > 60:
                errors.append(
                    f"{path} contains a term or alias longer than 60 characters"
                )
            if folded in local_spellings:
                errors.append(f"{path} repeats the same term or alias")
                continue
            local_spellings.add(folded)
            owner = glossary_spellings.get(folded)
            if owner is not None:
                errors.append(
                    f"{path} term or alias conflicts with glossary item {owner}"
                )
            else:
                glossary_spellings[folded] = str(index)

        term_evidence = strings(item.get("evidence_ids"))
        if not isinstance(item.get("evidence_ids"), list):
            errors.append(f"{path}.evidence_ids must be an array")
        if context_text and not term_evidence:
            errors.append(
                f"{path}.evidence_ids must cite the Skill-specific context explanation"
            )
        glossary_evidence_ids.update(term_evidence)

    components = collections["components"]
    if not components:
        errors.append("components needs at least one meaningful file or group")
    elif len(components) > 12:
        warnings.append("components is long; group low-value files by role")
    for index, item in enumerate(components):
        add_missing(
            errors,
            item,
            ("path", "role", "kind", "importance"),
            f"components[{index}]",
        )

    dependencies = collections["dependencies"]
    if not dependencies:
        errors.append("dependencies needs at least the required input or environment")
    for index, item in enumerate(dependencies):
        path = f"dependencies[{index}]"
        add_missing(
            errors,
            item,
            ("name", "kind", "purpose", "data_access", "fallback", "risk"),
            path,
        )
        setup = item.get("setup")
        if not isinstance(setup, dict):
            errors.append(f"{path}.setup must be an object")
            continue
        for field in ("authorization", "installation"):
            if not isinstance(setup.get(field), bool):
                errors.append(f"{path}.setup.{field} must be a boolean")
        if not isinstance(setup.get("note"), str):
            errors.append(f"{path}.setup.note must be a string")
        if (
            setup.get("authorization") is True
            or setup.get("installation") is True
        ) and not text(setup.get("note")):
            errors.append(
                f"{path}.setup.note must explain required authorization or installation"
            )

    def is_required_dependency(item: dict[str, Any]) -> bool:
        kind = text(item.get("kind")).lower()
        return (
            kind == "required"
            or kind.startswith("required_")
            or kind.startswith("missing_required")
            or kind in {"runtime", "core", "required_tool"}
        )

    required_dependencies = [
        item for item in dependencies if is_required_dependency(item)
    ]
    requires_installation = any(
        isinstance(item.get("setup"), dict)
        and item["setup"].get("installation") is True
        for item in required_dependencies
    )
    requires_authorization = any(
        isinstance(item.get("setup"), dict)
        and item["setup"].get("authorization") is True
        for item in required_dependencies
    )
    has_missing_required_capability = any(
        text(item.get("kind")).lower().startswith("missing_required")
        for item in dependencies
    )
    has_required_install_step = any(
        text(item.get("kind")).lower() == "install"
        and item.get("required") is True
        for item in first_use_steps
    )
    has_required_authorize_step = any(
        text(item.get("kind")).lower() == "authorize"
        and item.get("required") is True
        for item in first_use_steps
    )
    if requires_installation and not has_required_install_step:
        errors.append(
            "first_use.steps needs a required install step for required dependencies"
        )
    if requires_authorization and not has_required_authorize_step:
        errors.append(
            "first_use.steps needs a required authorize step for required dependencies"
        )
    if has_missing_required_capability and first_use_status != "incomplete":
        errors.append(
            "first_use.status must be incomplete when a required capability is missing"
        )
    if (
        first_use_status == "ready"
        and (requires_installation or requires_authorization)
    ):
        errors.append(
            "first_use.status cannot be ready while required setup is outstanding"
        )
    if first_use_steps and not any(
        text(item.get("kind")).lower() == "start" for item in first_use_steps
    ):
        warnings.append("first_use.steps should end with a start action")

    for name in ("strengths", "limitations", "lessons"):
        items = collections[name]
        if not items:
            errors.append(f"{name} needs at least one evidence-backed item")
        elif len(items) > 5:
            warnings.append(f"{name} is long; prefer two to four items")
        for index, item in enumerate(items):
            add_missing(errors, item, ("title", "plain"), f"{name}[{index}]")
            item_confidence = text(item.get("confidence") or "unknown").lower()
            if item_confidence not in CONFIDENCE_VALUES:
                errors.append(
                    f"{name}[{index}].confidence must be one of "
                    f"{sorted(CONFIDENCE_VALUES)}"
                )
            if name == "limitations":
                add_missing(errors, item, ("mitigation",), f"{name}[{index}]")
            if name == "lessons":
                add_missing(
                    errors,
                    item,
                    ("pattern", "copy_when", "caution"),
                    f"{name}[{index}]",
                )

    add_missing(errors, structure, ("root_label", "completeness", "default_node_id"), "structure")
    completeness = text(structure.get("completeness")).lower()
    if completeness not in STRUCTURE_COMPLETENESS:
        errors.append(
            f"structure.completeness must be one of {sorted(STRUCTURE_COMPLETENESS)}"
        )
    nodes = objects(structure.get("nodes"))
    if not isinstance(structure.get("nodes"), list):
        errors.append("structure.nodes must be an array")
    elif not nodes:
        errors.append("structure.nodes needs at least one real file or directory")

    node_ids: set[str] = set()
    nodes_by_id: dict[str, dict[str, Any]] = {}
    paths: set[str] = set()
    for index, node in enumerate(nodes):
        path = f"structure.nodes[{index}]"
        add_missing(
            errors,
            node,
            ("node_id", "path", "node_type", "kind", "name", "role", "importance"),
            path,
        )
        node_id = text(node.get("node_id"))
        if node_id and not EVIDENCE_ID_RE.fullmatch(node_id):
            errors.append(f"{path}.node_id contains unsupported characters")
        elif node_id in node_ids:
            errors.append(f"{path}.node_id duplicates {node_id}")
        node_ids.add(node_id)
        if node_id:
            nodes_by_id[node_id] = node

        relative = text(node.get("path"))
        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts:
            errors.append(f"{path}.path must stay relative to the Skill root")
        elif root is not None:
            resolved = (root / candidate).resolve()
            try:
                resolved.relative_to(root)
            except ValueError:
                errors.append(f"{path}.path escapes the Skill root")
            else:
                node_type = text(node.get("node_type")).lower()
                if not resolved.exists():
                    errors.append(f"{path}.path does not exist: {relative}")
                elif node_type == "file" and not resolved.is_file():
                    errors.append(f"{path}.path is not a file: {relative}")
                elif node_type == "directory" and not resolved.is_dir():
                    errors.append(f"{path}.path is not a directory: {relative}")
        normalized_path = relative.rstrip("/")
        if normalized_path in paths:
            errors.append(f"{path}.path duplicates another structure path")
        paths.add(normalized_path)

        node_type = text(node.get("node_type")).lower()
        if node_type not in STRUCTURE_NODE_TYPES:
            errors.append(f"{path}.node_type must be one of {sorted(STRUCTURE_NODE_TYPES)}")
        kind = text(node.get("kind")).lower()
        if kind not in STRUCTURE_KINDS:
            errors.append(f"{path}.kind must be one of {sorted(STRUCTURE_KINDS)}")
        if not isinstance(node.get("core"), bool):
            errors.append(f"{path}.core must be a boolean")
        if not isinstance(node.get("default_expanded"), bool):
            errors.append(f"{path}.default_expanded must be a boolean")
        child_count = node.get("child_count")
        if not isinstance(child_count, int) or isinstance(child_count, bool) or child_count < 0:
            errors.append(f"{path}.child_count must be a non-negative integer")
        if not isinstance(node.get("relations"), list):
            errors.append(f"{path}.relations must be an array")
        if not isinstance(node.get("evidence_ids"), list):
            errors.append(f"{path}.evidence_ids must be an array")

    direct_children: dict[str, int] = {}
    for index, node in enumerate(nodes):
        path = f"structure.nodes[{index}]"
        node_id = text(node.get("node_id"))
        parent_id = text(node.get("parent_id"))
        if parent_id:
            parent = nodes_by_id.get(parent_id)
            if parent is None:
                errors.append(f"{path}.parent_id references unknown node {parent_id}")
            elif text(parent.get("node_type")).lower() != "directory":
                errors.append(f"{path}.parent_id must reference a directory")
            direct_children[parent_id] = direct_children.get(parent_id, 0) + 1
        seen: set[str] = set()
        cursor = parent_id
        while cursor:
            if cursor == node_id or cursor in seen:
                errors.append(f"{path}.parent_id creates a cycle")
                break
            seen.add(cursor)
            parent = nodes_by_id.get(cursor)
            if parent is None:
                break
            cursor = text(parent.get("parent_id"))

        relations = strings(node.get("relations"))
        for relation in relations:
            if relation.rstrip("/") not in paths:
                errors.append(f"{path}.relations references unknown path {relation}")

    for index, node in enumerate(nodes):
        expected = direct_children.get(text(node.get("node_id")), 0)
        if node.get("child_count") != expected:
            errors.append(
                f"structure.nodes[{index}].child_count must be {expected}"
            )
    default_node_id = text(structure.get("default_node_id"))
    if default_node_id and default_node_id not in nodes_by_id:
        errors.append("structure.default_node_id must reference an existing node")

    research_status = text(meta.get("research_status")).lower()
    alternatives = collections["alternatives"]
    if not alternatives:
        warnings.append("alternatives is empty; include substitutes or explain the omission")
    for index, item in enumerate(alternatives):
        path = f"alternatives[{index}]"
        add_missing(errors, item, ("name", "category", "best_at", "tradeoff"), path)
        category = text(item.get("category")).lower()
        if category not in ALTERNATIVE_CATEGORIES:
            errors.append(
                f"{path}.category must be one of {sorted(ALTERNATIVE_CATEGORIES)}"
            )
        source_url = text(item.get("source_url"))
        if source_url and not is_safe_https_url(source_url):
            errors.append(f"{path}.source_url must be a safe HTTPS URL")
        if category in {"direct", "competitor"} and not is_safe_https_url(source_url):
            errors.append(
                f"{path} names a competitor and must provide an HTTPS source_url"
            )
        if research_status in RESEARCH_PERFORMED and category in {"direct", "competitor"}:
            add_missing(
                errors,
                item,
                ("source_url", "source_label", "retrieved_at"),
                path,
            )
        elif source_url:
            add_missing(errors, item, ("source_label", "retrieved_at"), path)
        elif any(
            text(item.get(field))
            for field in ("source_label", "retrieved_at")
        ):
            errors.append(f"{path} has incomplete source metadata")
        if (
            research_status not in RESEARCH_PERFORMED
            and any(
                text(item.get(field))
                for field in ("source_url", "source_label", "retrieved_at")
            )
        ):
            warnings.append(f"{path} has source metadata but research_status is not performed")

    evidence = collections["evidence"]
    evidence_ids: set[str] = set()
    for index, item in enumerate(evidence):
        path = f"evidence[{index}]"
        evidence_id = text(item.get("id"))
        if not evidence_id:
            errors.append(f"{path}.id must be a non-empty string")
        elif not EVIDENCE_ID_RE.fullmatch(evidence_id):
            errors.append(f"{path}.id contains unsupported characters")
        elif evidence_id in evidence_ids:
            errors.append(f"{path}.id duplicates {evidence_id}")
        evidence_ids.add(evidence_id)
        claim_type = text(item.get("claim_type")).lower()
        if claim_type not in CLAIM_TYPES:
            errors.append(f"{path}.claim_type must be one of {sorted(CLAIM_TYPES)}")
        excerpt = text(item.get("excerpt"))
        if not excerpt:
            errors.append(f"{path}.excerpt must be a non-empty string")
        elif len(excerpt) > 280:
            warnings.append(f"{path}.excerpt is long; keep only the supporting fragment")
        if claim_type == "researched":
            add_missing(errors, item, ("url", "source_label", "retrieved_at"), path)
            if text(item.get("url")) and not is_safe_https_url(item.get("url")):
                errors.append(f"{path}.url must be a safe HTTPS URL")
        else:
            validate_local_evidence(item, path, root, errors, warnings)

    referenced: set[str] = set()
    evidence_collections = (
        "triggers",
        "workflow",
        "components",
        "dependencies",
        "strengths",
        "limitations",
        "lessons",
    )
    for name in evidence_collections:
        for index, item in enumerate(collections[name]):
            ids = strings(item.get("evidence_ids"))
            if not ids:
                warnings.append(f"{name}[{index}] has no evidence_ids")
            referenced.update(ids)
    for index, item in enumerate(first_use_steps):
        ids = strings(item.get("evidence_ids"))
        referenced.update(ids)
    for index, item in enumerate(author_installation):
        ids = strings(item.get("evidence_ids"))
        referenced.update(ids)
    for index, item in enumerate(declared_platforms):
        ids = strings(item.get("evidence_ids"))
        referenced.update(ids)
    referenced.update(strings(compatibility.get("evidence_ids")))
    for index, item in enumerate(compatibility_reasons):
        ids = strings(item.get("evidence_ids"))
        referenced.update(ids)
    referenced.update(invocation_evidence_ids)
    for index, item in enumerate(preview_steps):
        ids = strings(item.get("evidence_ids"))
        referenced.update(ids)
    for index, node in enumerate(nodes):
        ids = strings(node.get("evidence_ids"))
        if text(node.get("node_type")).lower() == "file" and not ids:
            warnings.append(f"structure.nodes[{index}] has no evidence_ids")
        referenced.update(ids)
    referenced.update(scene_evidence_ids)
    referenced.update(glossary_evidence_ids)
    missing_evidence = sorted(referenced - evidence_ids)
    if missing_evidence:
        errors.append(f"unknown evidence ids referenced: {', '.join(missing_evidence)}")
    unused_evidence = sorted(evidence_ids - referenced)
    if unused_evidence:
        warnings.append(f"unreferenced evidence ids: {', '.join(unused_evidence)}")

    for path, value in all_strings(data):
        if "\u2014" in value or "\u2013" in value:
            errors.append(f"{path} contains an em dash or en dash")
        if HTML_RE.search(value):
            errors.append(f"{path} contains raw HTML")
        if VAGUE_PRAISE_RE.search(value):
            warnings.append(
                f"{path} contains vague praise; replace it with a concrete claim"
            )

    counts = {name: len(collections[name]) for name in collection_names}
    counts["next_actions"] = len(next_actions)
    counts["scene_explanation"] = 1 if scene else 0
    counts["glossary"] = len(glossary)
    counts["invocation"] = 1 if invocation else 0
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": sorted(set(warnings)),
        "counts": counts,
    }


def main() -> None:
    args = parse_args()
    report_path = Path(args.report_json)
    try:
        data = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"validate_report_data: cannot read report JSON: {exc}", file=sys.stderr)
        raise SystemExit(2)

    root = Path(args.target_root).resolve() if args.target_root else None
    result = validate(data, root)
    if args.json_output:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        for warning in result["warnings"]:
            print(f"warning: {warning}")
        for error in result["errors"]:
            print(f"error: {error}", file=sys.stderr)
        if result["ok"]:
            print("Report data is valid.")
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
