#!/usr/bin/env python3
"""Validate structure, accessibility basics, and offline safety of a report."""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


REQUIRED_IDS = {
    "u-summary",
    "u-triggers",
    "u-story",
    "u-structure",
    "u-lessons",
    "u-cautions",
    "summary",
    "problem",
    "triggers",
    "workflow",
    "components",
    "dependencies",
    "strengths",
    "limitations",
    "lessons",
    "alternatives",
    "conclusion",
    "evidence",
}
RESOURCE_ATTRIBUTES = {
    ("script", "src"),
    ("img", "src"),
    ("img", "srcset"),
    ("source", "src"),
    ("source", "srcset"),
    ("video", "src"),
    ("video", "poster"),
    ("audio", "src"),
    ("iframe", "src"),
    ("object", "data"),
    ("embed", "src"),
    ("form", "action"),
}
NETWORK_JS_RE = re.compile(
    r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts)\s*\(",
    re.IGNORECASE,
)
CSS_EXTERNAL_RE = re.compile(
    r"""(?ix)
    @import\s+
    |
    url\(\s*['"]?(?!data:|\#)(?:https?:|//)
    """
)
PLACEHOLDER_RE = re.compile(r"__[A-Z0-9_]+__|\bTODO\b|\[TODO[:\]]")


class ReportParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.anchors: list[str] = []
        self.resources: list[tuple[str, str, str]] = []
        self.styles: list[str] = []
        self.scripts: list[str] = []
        self.visible_text: list[str] = []
        self.lang = ""
        self.title_parts: list[str] = []
        self.in_title = False
        self.in_style = False
        self.in_script = False
        self.viewport = False
        self.color_scheme = ""
        self.csp = ""
        self.main_count = 0
        self.h1_count = 0
        self.section_stack: list[str] = []
        self.section_text: dict[str, list[str]] = {}
        self.mode_buttons: set[str] = set()
        self.mode_panels: set[str] = set()
        self.mode_navs: set[str] = set()
        self.mode_panels_hidden_in_source: list[str] = []
        self.trigger_choices = 0
        self.story_choices = 0
        self.structure_choices = 0
        self.structure_fallback_items = 0
        self.journey_steps = 0
        self.journey_indexes: list[str] = []
        self.journey_disclosures = 0
        self.file_groups = 0
        self.open_file_groups = 0
        self.evidence_groups = 0
        self.open_evidence_groups = 0
        self.evidence_items = 0
        self.summary_marks = 0
        self.setup_badges = 0
        self.required_setup_badges = 0
        self.understand_flow_items = 0
        self.understand_lessons = 0
        self.understand_cautions = 0
        self.understand_caution_proofs = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {name.lower(): value or "" for name, value in attrs}
        tag = tag.lower()
        if tag == "html":
            self.lang = attributes.get("lang", "")
        if tag == "title":
            self.in_title = True
        if tag == "style":
            self.in_style = True
        if tag == "script":
            self.in_script = True
        if tag == "main":
            self.main_count += 1
        if tag == "h1":
            self.h1_count += 1
        if tag == "section":
            section_id = attributes.get("id", "")
            self.section_stack.append(section_id)
            if section_id:
                self.section_text.setdefault(section_id, [])
        if attributes.get("id"):
            self.ids.append(attributes["id"])
        if attributes.get("data-mode-button"):
            self.mode_buttons.add(attributes["data-mode-button"])
        if attributes.get("data-mode-panel"):
            mode = attributes["data-mode-panel"]
            self.mode_panels.add(mode)
            if "hidden" in attributes:
                self.mode_panels_hidden_in_source.append(mode)
        if attributes.get("data-mode-nav"):
            self.mode_navs.add(attributes["data-mode-nav"])
        if "data-trigger-choice" in attributes:
            self.trigger_choices += 1
        if "data-story-choice" in attributes:
            self.story_choices += 1
        if "data-structure-choice" in attributes:
            self.structure_choices += 1
        if "u-structure-fallback-item" in attributes.get("class", "").split():
            self.structure_fallback_items += 1
        if "journey-step" in attributes.get("class", "").split():
            self.journey_steps += 1
        classes = attributes.get("class", "").split()
        if "journey-detail" in classes:
            self.journey_disclosures += 1
        if "file-group" in classes:
            self.file_groups += 1
            if "open" in attributes:
                self.open_file_groups += 1
        if "evidence-group" in classes:
            self.evidence_groups += 1
            if "open" in attributes:
                self.open_evidence_groups += 1
        if "evidence-item" in classes:
            self.evidence_items += 1
        if "summary-mark" in classes:
            self.summary_marks += 1
        if "setup-badge" in classes:
            self.setup_badges += 1
        if "u-flow-item" in classes:
            self.understand_flow_items += 1
        if "u-lesson" in classes:
            self.understand_lessons += 1
        if "u-caution-item" in classes:
            self.understand_cautions += 1
        if "u-caution-proof" in classes:
            self.understand_caution_proofs += 1
        if attributes.get("data-requires-authorization") == "true":
            self.required_setup_badges += 1
        if attributes.get("data-requires-installation") == "true":
            self.required_setup_badges += 1
        if attributes.get("data-journey-index"):
            self.journey_indexes.append(attributes["data-journey-index"])
        if tag == "a" and attributes.get("href", "").startswith("#"):
            self.anchors.append(attributes["href"][1:])
        if tag == "meta" and attributes.get("name", "").lower() == "viewport":
            self.viewport = True
        if tag == "meta" and attributes.get("name", "").lower() == "color-scheme":
            self.color_scheme = attributes.get("content", "")
        if (
            tag == "meta"
            and attributes.get("http-equiv", "").lower() == "content-security-policy"
        ):
            self.csp = attributes.get("content", "")
        if tag == "link" and attributes.get("href"):
            self.resources.append((tag, "href", attributes["href"]))
        for resource_tag, attribute in RESOURCE_ATTRIBUTES:
            if tag == resource_tag and attributes.get(attribute):
                self.resources.append((tag, attribute, attributes[attribute]))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title":
            self.in_title = False
        if tag == "style":
            self.in_style = False
        if tag == "script":
            self.in_script = False
        if tag == "section" and self.section_stack:
            self.section_stack.pop()

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        elif self.in_style:
            self.styles.append(data)
        elif self.in_script:
            self.scripts.append(data)
        elif data.strip():
            self.visible_text.append(data)
            if self.section_stack and self.section_stack[-1]:
                self.section_text.setdefault(self.section_stack[-1], []).append(data)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Check a generated Skill explanation report."
    )
    parser.add_argument("html_file")
    parser.add_argument("--max-bytes", type=int, default=3_000_000)
    parser.add_argument("--json", action="store_true", dest="json_output")
    return parser.parse_args()


def validate(path: Path, max_bytes: int) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return {"ok": False, "errors": [f"cannot read file: {exc}"], "warnings": []}

    if len(raw) > max_bytes:
        errors.append(f"file is {len(raw)} bytes; limit is {max_bytes}")
    try:
        source = raw.decode("utf-8")
    except UnicodeDecodeError:
        errors.append("file is not valid UTF-8")
        source = raw.decode("utf-8", errors="replace")

    parser = ReportParser()
    try:
        parser.feed(source)
        parser.close()
    except Exception as exc:
        errors.append(f"HTML parser failed: {exc}")

    if not source.lstrip().lower().startswith("<!doctype html>"):
        errors.append("missing <!doctype html>")
    if not parser.lang:
        errors.append("html element needs a language")
    if not "".join(parser.title_parts).strip():
        errors.append("document title is empty")
    if not parser.viewport:
        errors.append("viewport meta tag is missing")
    if parser.color_scheme.strip().lower() != "light":
        errors.append("report must declare one fixed light color scheme")
    if parser.main_count != 1:
        errors.append(f"expected one main element, found {parser.main_count}")
    if parser.h1_count != 1:
        errors.append(f"expected one h1, found {parser.h1_count}")

    duplicate_ids = sorted({item for item in parser.ids if parser.ids.count(item) > 1})
    if duplicate_ids:
        errors.append(f"duplicate ids: {', '.join(duplicate_ids)}")
    missing_sections = sorted(REQUIRED_IDS - set(parser.ids))
    if missing_sections:
        errors.append(f"missing required section ids: {', '.join(missing_sections)}")
    empty_sections = sorted(
        section_id
        for section_id in REQUIRED_IDS
        if not "".join(parser.section_text.get(section_id, [])).strip()
    )
    if empty_sections:
        errors.append(f"required sections have no static text: {', '.join(empty_sections)}")
    expected_modes = {"understand", "professional"}
    if parser.mode_buttons != expected_modes:
        errors.append("mode switch must provide understand and professional buttons")
    if parser.mode_panels != expected_modes:
        errors.append("report must provide understand and professional panels")
    if parser.mode_navs != expected_modes:
        errors.append("chapter navigation must provide both mode-specific lists")
    if parser.mode_panels_hidden_in_source:
        errors.append(
            "mode panels must not be hidden before JavaScript runs: "
            + ", ".join(parser.mode_panels_hidden_in_source)
        )
    if parser.trigger_choices < 3:
        errors.append("understand mode needs at least three trigger choices")
    if not 2 <= parser.story_choices <= 5:
        errors.append("understand mode needs two to five task-story choices")
    if parser.structure_choices < 1:
        errors.append("understand mode needs a selectable structure tree")
    if parser.structure_fallback_items < 1:
        errors.append("understand mode needs no-JavaScript structure disclosures")
    expected_journey_indexes = [
        str(index) for index in range(1, parser.journey_steps + 1)
    ]
    if parser.journey_steps < 1:
        errors.append("professional workflow needs at least one journey step")
    elif parser.journey_indexes != expected_journey_indexes:
        errors.append("professional workflow journey indexes must be continuous")
    if parser.journey_disclosures != parser.journey_steps:
        errors.append("every professional workflow step needs one detail disclosure")
    if parser.file_groups < 1:
        errors.append("professional components need at least one collapsible file group")
    if parser.open_file_groups:
        errors.append("professional component groups must be collapsed by default")
    if parser.evidence_groups < 1:
        errors.append("professional evidence needs at least one source group")
    if parser.evidence_items < 1:
        errors.append("professional evidence needs at least one evidence item")
    if parser.open_evidence_groups:
        errors.append("professional evidence source groups must be collapsed by default")
    if parser.summary_marks:
        errors.append("professional summary must not use decorative mark tiles")
    if parser.setup_badges != parser.required_setup_badges:
        errors.append("dependency setup badges do not match setup requirements")
    if parser.understand_flow_items != 3:
        errors.append("understand summary needs exactly three independent flow items")
    if not 1 <= parser.understand_lessons <= 3:
        errors.append("understand mode needs one to three lesson cards")
    if not 1 <= parser.understand_cautions <= 3:
        errors.append("understand mode needs one to three caution cards")
    if parser.understand_caution_proofs != parser.understand_cautions:
        errors.append("every understand caution needs one reasoning disclosure")
    broken_anchors = sorted(
        {anchor for anchor in parser.anchors if anchor and anchor not in set(parser.ids)}
    )
    if broken_anchors:
        errors.append(f"broken local anchors: {', '.join(broken_anchors)}")

    for tag, attribute, value in parser.resources:
        if tag == "img" and attribute in {"src", "srcset"} and value.startswith("data:"):
            continue
        if tag == "form" and attribute == "action" and value in {"", "#"}:
            continue
        errors.append(f"external runtime resource: <{tag} {attribute}={value!r}>")

    css = "\n".join(parser.styles)
    if CSS_EXTERNAL_RE.search(css):
        errors.append("CSS contains an external @import or URL")
    if not re.search(r"\.u-flow-item:hover\b", css):
        errors.append("understand summary flow needs a hover reading state")
    if "repeat(auto-fit, minmax(300px, 1fr))" not in css:
        errors.append("professional triggers need an adaptive grid")
    if "grid-template-columns: repeat(2, minmax(0, 1fr))" not in css:
        errors.append("professional evidence needs a compact two-column index")
    if not re.search(
        r"\.evidence-grid\s*\{[^}]*grid-template-columns:\s*1fr",
        css,
        re.DOTALL,
    ):
        errors.append("professional evidence needs a one-column mobile fallback")
    if re.search(r"\.journey-step:hover\b", css):
        errors.append("non-interactive journey steps must not define a hover state")
    if "prefers-color-scheme" in css:
        errors.append("report must not switch away from the fixed light theme")
    for required_token in (
        "--canvas: #f5f2ed",
        "--surface: #ffffff",
        "--ink: #20201e",
        "--line: #dedad3",
    ):
        if required_token not in css:
            errors.append(f"neutral visual token missing: {required_token}")
    for retired_color in ("#1b735d", "#0b6551", "#dce9e3", "#63b09d", "#9fd9ca"):
        if retired_color in css.lower():
            errors.append(f"retired green visual token remains: {retired_color}")
    script = "\n".join(parser.scripts)
    if NETWORK_JS_RE.search(script):
        errors.append("inline JavaScript contains a networking API")
    if re.search(r"\bwindow\.addEventListener\(\s*['\"]scroll['\"]", script):
        errors.append("JavaScript uses a direct scroll event listener")

    if not parser.csp:
        errors.append("Content-Security-Policy meta tag is missing")
    else:
        lowered_csp = parser.csp.lower()
        for required in ("default-src 'none'", "connect-src 'none'", "object-src 'none'"):
            if required not in lowered_csp:
                errors.append(f"CSP is missing {required}")

    placeholders = sorted(set(PLACEHOLDER_RE.findall(source)))
    if placeholders:
        errors.append(f"unresolved placeholders found: {', '.join(placeholders)}")

    visible = "\n".join(parser.visible_text)
    if "\u2014" in visible or "\u2013" in visible:
        errors.append("visible copy contains an em dash or en dash")
    if "prefers-reduced-motion" not in css:
        warnings.append("no reduced-motion media query found")
    if ":focus-visible" not in css:
        warnings.append("no visible keyboard focus rule found")

    return {
        "ok": not errors,
        "path": str(path.resolve()),
        "bytes": len(raw),
        "errors": errors,
        "warnings": warnings,
        "checks": {
            "required_sections": len(REQUIRED_IDS),
            "ids": len(parser.ids),
            "local_anchors": len(parser.anchors),
            "runtime_resources": len(parser.resources),
            "mode_buttons": len(parser.mode_buttons),
            "structure_choices": parser.structure_choices,
            "journey_steps": parser.journey_steps,
            "journey_disclosures": parser.journey_disclosures,
            "file_groups": parser.file_groups,
            "evidence_groups": parser.evidence_groups,
            "evidence_items": parser.evidence_items,
            "setup_badges": parser.setup_badges,
            "understand_flow_items": parser.understand_flow_items,
            "understand_lessons": parser.understand_lessons,
            "understand_cautions": parser.understand_cautions,
        },
    }


def main() -> None:
    args = parse_args()
    if args.max_bytes < 1:
        print("validate_report: --max-bytes must be positive", file=sys.stderr)
        raise SystemExit(2)
    result = validate(Path(args.html_file), args.max_bytes)
    if args.json_output:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        status = "PASS" if result["ok"] else "FAIL"
        print(f"{status}: {result.get('path', args.html_file)}")
        for error in result["errors"]:
            print(f"  error: {error}")
        for warning in result["warnings"]:
            print(f"  warning: {warning}")
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
