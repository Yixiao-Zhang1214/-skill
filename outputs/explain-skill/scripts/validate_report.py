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
    "summary",
    "invocation",
    "first-use",
    "problem",
    "triggers",
    "workflow",
    "components",
    "dependencies",
    "design-review",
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
        self.section_ids: list[str] = []
        self.section_text: dict[str, list[str]] = {}
        self.mode_buttons = 0
        self.mode_panels = 0
        self.mode_navs = 0
        self.first_use_cards = 0
        self.first_use_prompts = 0
        self.invocation_cards = 0
        self.invocation_primary = 0
        self.invocation_statuses: list[str] = []
        self.invocation_copy_buttons = 0
        self.invocation_copy_targets: list[str] = []
        self.invocation_feedback = 0
        self.invocation_subskills = 0
        self.trigger_tables = 0
        self.trigger_rows = 0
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
        self.review_tabs = 0
        self.review_details = 0
        self.scene_roots = 0
        self.scene_types: list[str] = []
        self.scene_provenance = 0
        self.scene_interview_questions = 0
        self.scene_interview_answers = 0
        self.scene_playback_roots = 0
        self.scene_replay_buttons = 0
        self.scene_exchange_indexes: list[str] = []
        self.scene_collected_indexes: list[str] = []
        self.nav_launchers = 0
        self.nav_backdrops = 0
        self.workflow_full = 0
        self.explainable_terms = 0
        self.explainable_term_descriptions: list[str] = []
        self.term_descriptions = 0
        self.term_tooltip_portals = 0
        self.legacy_technical_terms = 0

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
                self.section_ids.append(section_id)
                self.section_text.setdefault(section_id, [])
        if attributes.get("id"):
            self.ids.append(attributes["id"])
        if attributes.get("data-mode-button"):
            self.mode_buttons += 1
        if attributes.get("data-mode-panel"):
            self.mode_panels += 1
        if attributes.get("data-mode-nav"):
            self.mode_navs += 1
        classes = attributes.get("class", "").split()
        if "first-use-card" in classes:
            self.first_use_cards += 1
        if "first-use-prompt" in classes:
            self.first_use_prompts += 1
        if "invocation-card" in classes:
            self.invocation_cards += 1
            self.invocation_statuses.append(
                attributes.get("data-invocation-status", "")
            )
        if "invocation-primary" in classes:
            self.invocation_primary += 1
        if "invocation-subskills" in classes:
            self.invocation_subskills += 1
        if "copy-feedback" in classes:
            self.invocation_feedback += 1
        if "data-copy-invocation" in attributes:
            self.invocation_copy_buttons += 1
            self.invocation_copy_targets.append(
                attributes.get("data-copy-target", "")
            )
        if tag == "table" and "trigger-table" in classes:
            self.trigger_tables += 1
        if tag == "tr" and "trigger-row" in classes:
            self.trigger_rows += 1
        if "journey-step" in attributes.get("class", "").split():
            self.journey_steps += 1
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
        if attributes.get("data-review-tab"):
            self.review_tabs += 1
        if attributes.get("data-review-detail"):
            self.review_details += 1
        if "data-scene-explanation" in attributes:
            self.scene_roots += 1
            self.scene_types.append(attributes.get("data-scene-type", ""))
        if "scene-provenance" in classes:
            self.scene_provenance += 1
        if "scene-interview-question" in classes:
            self.scene_interview_questions += 1
        if "scene-interview-answer" in classes:
            self.scene_interview_answers += 1
        if "data-scene-playback" in attributes:
            self.scene_playback_roots += 1
        if "data-scene-replay" in attributes:
            self.scene_replay_buttons += 1
        if attributes.get("data-scene-exchange"):
            self.scene_exchange_indexes.append(attributes["data-scene-exchange"])
        if "data-scene-collected-item" in attributes:
            self.scene_collected_indexes.append(attributes.get("data-scene-index", ""))
        if "data-nav-launch" in attributes:
            self.nav_launchers += 1
        if "data-nav-backdrop" in attributes:
            self.nav_backdrops += 1
        if "workflow-full" in classes:
            self.workflow_full += 1
        if "data-explainable-term" in attributes:
            self.explainable_terms += 1
            self.explainable_term_descriptions.append(
                attributes.get("aria-describedby", "")
            )
        if "explainable-term-description" in classes:
            self.term_descriptions += 1
        if attributes.get("role") == "tooltip" and "term-tooltip-portal" in classes:
            self.term_tooltip_portals += 1
        if "data-technical-term" in attributes or "technical-term" in classes:
            self.legacy_technical_terms += 1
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
    expected_section_order = [
        "summary",
        "invocation",
        "problem",
        "triggers",
        "workflow",
        "first-use",
        "components",
        "dependencies",
        "design-review",
        "alternatives",
        "conclusion",
        "evidence",
    ]
    ordered_positions = [
        parser.section_ids.index(section_id)
        for section_id in expected_section_order
        if section_id in parser.section_ids
    ]
    if ordered_positions != sorted(ordered_positions):
        errors.append("report chapters are not in the required reading order")
    if parser.mode_buttons or parser.mode_panels or parser.mode_navs:
        errors.append("single report must not contain mode-switching controls or panels")
    if parser.first_use_cards > 5:
        errors.append("first-use chapter may contain at most five setup cards")
    if parser.first_use_prompts > 1:
        errors.append("first-use chapter may contain at most one starting prompt")
    if parser.first_use_cards + parser.first_use_prompts < 1:
        errors.append("first-use chapter needs a setup card or starting prompt")
    if parser.invocation_cards != 1:
        errors.append("invocation chapter needs exactly one main invocation card")
    if parser.invocation_primary != 1:
        errors.append("invocation chapter needs exactly one primary content region")
    if parser.invocation_statuses and parser.invocation_statuses[0] not in {
        "direct",
        "adaptation_needed",
        "unknown",
    }:
        errors.append("invocation card has an unsupported compatibility status")
    if (
        parser.invocation_statuses
        and parser.invocation_statuses[0] in {"direct", "adaptation_needed"}
        and parser.invocation_copy_buttons < 1
    ):
        errors.append("a usable invocation needs at least one copy control")
    if parser.invocation_feedback != parser.invocation_copy_buttons:
        errors.append("every invocation copy control needs one live feedback region")
    missing_copy_targets = sorted(
        target
        for target in parser.invocation_copy_targets
        if not target or target not in set(parser.ids)
    )
    if missing_copy_targets:
        errors.append("invocation copy controls have missing data-copy-target elements")
    if parser.invocation_subskills > 1:
        errors.append("invocation chapter may contain at most one subskill region")
    if parser.trigger_tables != 1:
        errors.append("triggers chapter needs one semantic table")
    if parser.trigger_rows < 1:
        errors.append("triggers chapter needs at least one table row")
    expected_journey_indexes = [
        str(index) for index in range(1, parser.journey_steps + 1)
    ]
    if parser.journey_steps < 1:
        errors.append("workflow needs at least one journey step")
    elif parser.journey_indexes != expected_journey_indexes:
        errors.append("workflow journey indexes must be continuous")
    if parser.journey_disclosures != parser.journey_steps:
        errors.append("every workflow step needs one detail disclosure")
    if parser.file_groups < 1:
        errors.append("components need at least one collapsible file group")
    if parser.open_file_groups:
        errors.append("professional component groups must be collapsed by default")
    if parser.evidence_groups < 1:
        errors.append("evidence needs at least one source group")
    if parser.evidence_items < 1:
        errors.append("evidence needs at least one evidence item")
    if parser.open_evidence_groups:
        errors.append("professional evidence source groups must be collapsed by default")
    if parser.summary_marks:
        errors.append("summary must not use decorative mark tiles")
    if parser.setup_badges != parser.required_setup_badges:
        errors.append("dependency setup badges do not match setup requirements")
    if parser.review_tabs != 3:
        errors.append("design review needs exactly three category tabs")
    if parser.review_details < 3:
        errors.append("design review needs at least one item per category")
    if parser.nav_launchers != 1:
        errors.append("report needs exactly one small-screen navigation launcher")
    if parser.nav_backdrops != 1:
        errors.append("report needs exactly one navigation backdrop")
    if "report-directory" not in parser.ids:
        errors.append("report needs an addressable navigation directory")
    if parser.scene_roots > 1:
        errors.append("workflow may contain at most one scene explanation")
    if parser.scene_roots == 1:
        allowed_scene_types = {
            "collaboration_chat",
            "sequential_pipeline",
            "review_editorial",
            "evidence_board",
            "guided_interview",
            "monitoring_room",
        }
        if parser.scene_types[0] not in allowed_scene_types:
            errors.append("scene explanation has an unsupported scene type")
        if parser.scene_provenance != 1:
            errors.append("scene explanation needs exactly one provenance label")
        if parser.workflow_full != 1:
            errors.append("scene explanation needs one full-workflow disclosure")
        if parser.scene_types[0] == "guided_interview":
            if not parser.scene_interview_questions:
                errors.append("guided interview needs at least one prompt bubble")
            if parser.scene_interview_questions != parser.scene_interview_answers:
                errors.append(
                    "guided interview prompt and result bubble counts must match"
                )
            if parser.scene_playback_roots != 1:
                errors.append("guided interview needs exactly one playback controller")
            if parser.scene_replay_buttons != 1:
                errors.append("guided interview needs exactly one replay button")
            if len(parser.scene_exchange_indexes) != parser.scene_interview_questions:
                errors.append("guided interview exchanges need stable sequence indexes")
            if parser.scene_exchange_indexes != parser.scene_collected_indexes:
                errors.append("guided interview exchanges and collected items must align")
        elif parser.scene_playback_roots or parser.scene_replay_buttons:
            errors.append("only guided interview scenes may use message playback")
    elif parser.workflow_full:
        errors.append("full-workflow disclosure must accompany a scene explanation")
    if parser.explainable_terms != parser.term_descriptions:
        errors.append("every explainable term needs exactly one static description")
    if parser.term_tooltip_portals != 1:
        errors.append("report needs exactly one top-level term tooltip portal")
    if parser.legacy_technical_terms:
        errors.append("legacy technical-term components must use explainable-term")
    missing_term_descriptions = sorted(
        {
            description
            for description in parser.explainable_term_descriptions
            if not description or description not in set(parser.ids)
        }
    )
    if missing_term_descriptions:
        errors.append("explainable terms have missing aria-describedby targets")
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
    if not re.search(r"\.first-use-card\b", css):
        errors.append("first-use chapter needs setup card styling")
    if not re.search(r"\.invocation-card\b", css):
        errors.append("invocation chapter needs main card styling")
    if not re.search(r"\.invocation-copy\b", css):
        errors.append("invocation chapter needs progressive copy-control styling")
    if not re.search(r"\.trigger-table\b", css):
        errors.append("triggers chapter needs table styling")
    if not re.search(r"\.scene-explanation\b", css):
        errors.append("report template needs scene explanation styling")
    if not re.search(r"\.explainable-term\b", css):
        errors.append("report template needs explainable term styling")
    if not re.search(r"\.term-tooltip-portal\b", css):
        errors.append("report template needs the top-level term tooltip portal")
    for width in ("62%", "78%", "84%", "92%"):
        if f"max-width: {width}" not in css:
            errors.append(
                f"guided interview needs the {width} responsive bubble width"
            )
    if re.search(r"\.(?:technical-term|technical-tooltip)\b", css):
        errors.append("legacy technical tooltip styling must be removed")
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
            "mode_buttons": parser.mode_buttons,
            "first_use_cards": parser.first_use_cards,
            "first_use_prompts": parser.first_use_prompts,
            "invocation_cards": parser.invocation_cards,
            "invocation_copy_buttons": parser.invocation_copy_buttons,
            "invocation_subskills": parser.invocation_subskills,
            "trigger_tables": parser.trigger_tables,
            "trigger_rows": parser.trigger_rows,
            "journey_steps": parser.journey_steps,
            "journey_disclosures": parser.journey_disclosures,
            "file_groups": parser.file_groups,
            "evidence_groups": parser.evidence_groups,
            "evidence_items": parser.evidence_items,
            "setup_badges": parser.setup_badges,
            "review_tabs": parser.review_tabs,
            "review_details": parser.review_details,
            "scene_roots": parser.scene_roots,
            "explainable_terms": parser.explainable_terms,
            "term_descriptions": parser.term_descriptions,
            "term_tooltip_portals": parser.term_tooltip_portals,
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
