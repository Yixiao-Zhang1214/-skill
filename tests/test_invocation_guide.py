#!/usr/bin/env python3
"""Regression tests for invocation guidance and nested Skill relationships."""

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
    "invocation_build_report",
    SKILL_ROOT / "scripts" / "build_report.py",
)
VALIDATE_DATA = load_module(
    "invocation_validate_report_data",
    SKILL_ROOT / "scripts" / "validate_report_data.py",
)
VALIDATE_HTML = load_module(
    "invocation_validate_report",
    SKILL_ROOT / "scripts" / "validate_report.py",
)


class InvocationGuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.base = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.template = TEMPLATE.read_text(encoding="utf-8")

    def render(self, report: dict[str, object]) -> str:
        return BUILD_REPORT.render(
            BUILD_REPORT.validate_report(report),
            self.template,
        )

    def test_valid_invocation_is_counted_and_renders_static_copy(self) -> None:
        report = copy.deepcopy(self.base)

        result = VALIDATE_DATA.validate(report, None)

        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["counts"]["invocation"], 1)
        rendered = self.render(report)
        self.assertIn('id="invocation"', rendered)
        self.assertIn("怎么唤起它", rendered)
        self.assertIn("帮我看懂这个 Skill 是做什么的。", rendered)
        self.assertIn('data-copy-invocation', rendered)
        self.assertIn('aria-live="polite"', rendered)

        with tempfile.TemporaryDirectory() as raw:
            html_path = Path(raw) / "report.html"
            html_path.write_text(rendered, encoding="utf-8")
            html_result = VALIDATE_HTML.validate(html_path, 3_000_000)
        self.assertTrue(html_result["ok"], html_result["errors"])

    def test_invocation_follows_summary_before_problem(self) -> None:
        nav = self.template.split('<ol id="report-chapters">', 1)[1].split("</ol>", 1)[0]
        report = self.template.split('<main id="report">', 1)[1].split("</main>", 1)[0]
        expected = ("summary", "invocation", "problem", "triggers")

        nav_positions = [nav.index(f'href="#{chapter}"') for chapter in expected]
        report_positions = [report.index(f'id="{chapter}"') for chapter in expected]

        self.assertEqual(nav_positions, sorted(nav_positions))
        self.assertEqual(report_positions, sorted(report_positions))

    def test_automatic_subskill_cannot_have_a_direct_phrase(self) -> None:
        report = copy.deepcopy(self.base)
        report["invocation"]["subskills"][0]["phrase"] = "帮我研究竞品。"

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("automatic" in error and "phrase" in error for error in result["errors"]),
            result["errors"],
        )

    def test_unknown_invocation_cannot_claim_a_phrase(self) -> None:
        report = copy.deepcopy(self.base)
        report["usage_environment"]["compatibility"]["status"] = "unknown"
        report["invocation"]["status"] = "unknown"

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("unknown" in error and "primary" in error for error in result["errors"]),
            result["errors"],
        )

    def test_invocation_status_must_match_usage_environment(self) -> None:
        report = copy.deepcopy(self.base)
        report["invocation"]["status"] = "adaptation_needed"

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("usage_environment" in error for error in result["errors"]),
            result["errors"],
        )

    def test_direct_subskill_needs_a_phrase_and_unknown_does_not(self) -> None:
        report = copy.deepcopy(self.base)
        report["invocation"]["subskills"] = [
            {
                "name": "browser-user",
                "relationship": "direct",
                "phrase": "",
                "timing": "需要浏览公开网页时使用。",
                "note": "可以单独使用。",
                "evidence_ids": ["ev-research"],
            },
            {
                "name": "optional-helper",
                "relationship": "unknown",
                "phrase": "不要显示这句话",
                "timing": "文件只提到可能使用帮助能力。",
                "note": "能否单独使用暂不确定。",
                "evidence_ids": ["ev-research"],
            },
        ]

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("direct" in error and "phrase" in error for error in result["errors"]),
            result["errors"],
        )
        self.assertTrue(
            any("unknown" in error and "phrase" in error for error in result["errors"]),
            result["errors"],
        )

    def test_invocation_rejects_absolute_paths_and_secret_values(self) -> None:
        report = copy.deepcopy(self.base)
        report["invocation"]["primary"]["phrase"] = (
            "读取 /Users/example/private 并使用 token=secret-value-1234567890"
        )

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("sensitive" in error or "absolute" in error for error in result["errors"]),
            result["errors"],
        )

    def test_subskills_render_by_relationship_and_empty_group_is_omitted(self) -> None:
        report = copy.deepcopy(self.base)
        report["invocation"]["subskills"] = [
            {
                "name": "direct-helper",
                "relationship": "direct",
                "phrase": "帮我直接完成辅助任务。",
                "timing": "需要独立处理辅助任务时使用。",
                "note": "可以单独使用。",
                "evidence_ids": ["ev-research"],
            },
            {
                "name": "automatic-helper",
                "relationship": "automatic",
                "phrase": "",
                "timing": "主 Skill 执行到研究步骤时介入。",
                "note": "无需单独唤起。",
                "evidence_ids": ["ev-research"],
            },
            {
                "name": "unknown-helper",
                "relationship": "unknown",
                "phrase": "",
                "timing": "现有文件没有说明准确介入方式。",
                "note": "能否单独使用暂不确定。",
                "evidence_ids": ["ev-research"],
            },
        ]

        rendered = self.render(report)

        self.assertIn("它还会找谁帮忙", rendered)
        self.assertIn("可以单独使用", rendered)
        self.assertIn("由主 Skill 自动调用", rendered)
        self.assertIn("能否单独使用暂不确定", rendered)
        self.assertEqual(rendered.count('<button class="invocation-copy"'), 2)

        report["invocation"]["subskills"] = []
        rendered_without_subskills = self.render(report)
        self.assertNotIn('class="invocation-subskills"', rendered_without_subskills)

    def test_copy_controller_is_progressive_enhancement(self) -> None:
        self.assertIn("[data-copy-invocation]", self.template)
        self.assertIn("navigator.clipboard", self.template)
        self.assertIn("document.execCommand", self.template)
        self.assertIn("copy-feedback", self.template)
        self.assertIn(".js .invocation-copy", self.template)


if __name__ == "__main__":
    unittest.main()
