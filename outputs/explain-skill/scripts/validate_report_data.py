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
TRIGGER_KINDS = {"declared", "inferred", "non_trigger"}
CLAIM_TYPES = {"observed", "inferred", "researched", "unknown"}
RESEARCH_PERFORMED = {"performed", "complete", "completed", "researched"}
HTML_RE = re.compile(r"<\s*/?\s*[A-Za-z][^>]*>")
EVIDENCE_ID_RE = re.compile(r"[A-Za-z0-9_-]+")
VAGUE_PRAISE_RE = re.compile(
    r"\b(powerful|robust|seamless|revolutionary|next-generation|world-class)\b",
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
    if not 3 <= len(triggers) <= 5:
        warnings.append("triggers should normally contain three to five examples")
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

    workflow = collections["workflow"]
    if not 3 <= len(workflow) <= 8:
        warnings.append("workflow should normally contain three to eight actions")
    for index, item in enumerate(workflow):
        path = f"workflow[{index}]"
        add_missing(errors, item, ("action", "purpose", "input", "output"), path)
        if "optional" not in item or not isinstance(item.get("optional"), bool):
            errors.append(f"{path}.optional must be a boolean")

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
        add_missing(
            errors,
            item,
            ("name", "kind", "purpose", "data_access", "fallback", "risk"),
            f"dependencies[{index}]",
        )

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

    research_status = text(meta.get("research_status")).lower()
    alternatives = collections["alternatives"]
    if not alternatives:
        warnings.append("alternatives is empty; include substitutes or explain the omission")
    for index, item in enumerate(alternatives):
        path = f"alternatives[{index}]"
        add_missing(errors, item, ("name", "category", "best_at", "tradeoff"), path)
        if research_status in RESEARCH_PERFORMED:
            add_missing(
                errors,
                item,
                ("source_url", "source_label", "retrieved_at"),
                path,
            )
        elif any(
            text(item.get(field))
            for field in ("source_url", "source_label", "retrieved_at")
        ):
            warnings.append(
                f"{path} has source metadata but research_status is not performed"
            )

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
