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
        self.csp = ""
        self.main_count = 0
        self.h1_count = 0
        self.section_stack: list[str] = []
        self.section_text: dict[str, list[str]] = {}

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
        if tag == "a" and attributes.get("href", "").startswith("#"):
            self.anchors.append(attributes["href"][1:])
        if tag == "meta" and attributes.get("name", "").lower() == "viewport":
            self.viewport = True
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
    if "prefers-color-scheme" not in css:
        warnings.append("no automatic dark-mode media query found")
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
