#!/usr/bin/env python3
"""Regression tests for report-wide plain-language term explanations."""

from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import ModuleType


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "outputs" / "explain-skill"
FIXTURE = ROOT / "work" / "fixtures" / "explain-skill-report.json"
TEMPLATE = SKILL_ROOT / "assets" / "report-template.html"


def load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD_REPORT = load_module(
    "glossary_build_report",
    SKILL_ROOT / "scripts" / "build_report.py",
)
VALIDATE_DATA = load_module(
    "glossary_validate_report_data",
    SKILL_ROOT / "scripts" / "validate_report_data.py",
)
VALIDATE_HTML = load_module(
    "glossary_validate_report",
    SKILL_ROOT / "scripts" / "validate_report.py",
)


class GlossaryTooltipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.base = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.template = TEMPLATE.read_text(encoding="utf-8")
        cls.copy = BUILD_REPORT.labels("zh-CN")

    def glossary_item(
        self,
        term_id: str = "term-static-analysis",
        term: str = "静态分析",
        aliases: list[str] | None = None,
        context: str = "",
        evidence_ids: list[str] | None = None,
    ) -> dict[str, object]:
        return {
            "id": term_id,
            "term": term,
            "aliases": aliases or [],
            "plain_explanation": "只读取文件来理解内容，不会真正运行其中的代码。",
            "context_explanation": context,
            "evidence_ids": evidence_ids or [],
        }

    def test_marks_only_first_occurrence_in_one_chapter(self) -> None:
        fragment = "<p>静态分析先检查文件，静态分析不会执行代码。</p>"
        rendered = BUILD_REPORT.annotate_glossary_fragment(
            fragment,
            [self.glossary_item()],
            "summary",
            self.copy,
        )

        self.assertEqual(rendered.count("data-explainable-term"), 1)
        self.assertIn("静态分析不会执行代码", rendered)

    def test_same_term_can_be_explained_again_in_next_chapter(self) -> None:
        fragment = "<p>静态分析只读文件。</p>"
        first = BUILD_REPORT.annotate_glossary_fragment(
            fragment,
            [self.glossary_item()],
            "summary",
            self.copy,
        )
        second = BUILD_REPORT.annotate_glossary_fragment(
            fragment,
            [self.glossary_item()],
            "workflow",
            self.copy,
        )

        self.assertEqual(first.count("data-explainable-term"), 1)
        self.assertEqual(second.count("data-explainable-term"), 1)
        self.assertIn("chapter-summary", first)
        self.assertIn("chapter-workflow", second)

    def test_longest_term_wins_at_the_same_position(self) -> None:
        short = self.glossary_item("term-analysis", "分析")
        long = self.glossary_item("term-static-analysis", "静态分析")
        rendered = BUILD_REPORT.annotate_glossary_fragment(
            "<p>静态分析可以降低风险。</p>",
            [short, long],
            "summary",
            self.copy,
        )

        self.assertEqual(rendered.count("data-explainable-term"), 1)
        self.assertIn(">静态分析</button>", rendered)
        self.assertNotIn(">分析</button>", rendered)

    def test_skips_code_links_buttons_and_summaries(self) -> None:
        fragment = (
            "<code>静态分析</code>"
            "<a href=\"#x\">静态分析</a>"
            "<button>静态分析</button>"
            "<summary>静态分析</summary>"
            "<p>静态分析帮助理解文件。</p>"
        )
        rendered = BUILD_REPORT.annotate_glossary_fragment(
            fragment,
            [self.glossary_item()],
            "summary",
            self.copy,
        )

        self.assertIn("<code>静态分析</code>", rendered)
        self.assertIn('<a href="#x">静态分析</a>', rendered)
        self.assertIn("<button>静态分析</button>", rendered)
        self.assertIn("<summary>静态分析</summary>", rendered)
        self.assertEqual(rendered.count("data-explainable-term"), 1)

    def test_full_report_renders_one_portal_and_valid_static_descriptions(self) -> None:
        report = copy.deepcopy(self.base)
        report["glossary"] = [
            self.glossary_item(
                term_id="term-skill",
                term="Skill",
                aliases=["Agent Skill"],
            )
        ]
        data_result = VALIDATE_DATA.validate(report, None)
        self.assertTrue(data_result["ok"], data_result["errors"])

        rendered = BUILD_REPORT.render(
            BUILD_REPORT.validate_report(report),
            self.template,
        )
        self.assertGreater(rendered.count("data-explainable-term"), 1)
        self.assertEqual(rendered.count('id="term-tooltip-portal"'), 1)
        self.assertIn("data-term-description", rendered)
        self.assertIn("@media print", rendered)

        with tempfile.TemporaryDirectory() as raw:
            html_path = Path(raw) / "report.html"
            html_path.write_text(rendered, encoding="utf-8")
            html_result = VALIDATE_HTML.validate(html_path, 3_000_000)
        self.assertTrue(html_result["ok"], html_result["errors"])

    def test_old_report_without_glossary_or_scene_remains_valid(self) -> None:
        report = copy.deepcopy(self.base)
        report.pop("glossary", None)
        report.pop("scene_explanation", None)

        data_result = VALIDATE_DATA.validate(report, None)
        self.assertTrue(data_result["ok"], data_result["errors"])
        rendered = BUILD_REPORT.render(
            BUILD_REPORT.validate_report(report),
            self.template,
        )
        self.assertNotIn('<button class="explainable-term"', rendered)
        self.assertEqual(rendered.count('id="term-tooltip-portal"'), 1)

        with tempfile.TemporaryDirectory() as raw:
            html_path = Path(raw) / "report.html"
            html_path.write_text(rendered, encoding="utf-8")
            html_result = VALIDATE_HTML.validate(html_path, 3_000_000)
        self.assertTrue(html_result["ok"], html_result["errors"])

    def test_context_explanation_requires_evidence(self) -> None:
        report = copy.deepcopy(self.base)
        report["glossary"] = [
            self.glossary_item(
                context="这份报告用静态分析来避免执行陌生代码。",
            )
        ]

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("context explanation" in error for error in result["errors"]),
            result["errors"],
        )

    def test_alias_conflicts_are_rejected(self) -> None:
        report = copy.deepcopy(self.base)
        report["glossary"] = [
            self.glossary_item(
                term_id="term-one",
                term="静态分析",
                aliases=["static analysis"],
            ),
            self.glossary_item(
                term_id="term-two",
                term="static analysis",
            ),
        ]

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("conflicts with glossary item" in error for error in result["errors"]),
            result["errors"],
        )

    def test_tooltip_content_is_html_escaped(self) -> None:
        rendered = BUILD_REPORT.render_explainable_term(
            "<术语>",
            "通俗解释",
            "<script>alert(1)</script>",
            "unsafe",
            "plain_explanation",
        )

        self.assertIn("&lt;术语&gt;", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)
        self.assertNotIn("<script>", rendered)


if __name__ == "__main__":
    unittest.main()
