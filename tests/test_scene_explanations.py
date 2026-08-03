#!/usr/bin/env python3
"""Regression tests for scene explanations and opt-in technical-name tooltips."""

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
SCENE_TYPES = (
    "collaboration_chat",
    "sequential_pipeline",
    "review_editorial",
    "evidence_board",
    "guided_interview",
    "monitoring_room",
)


def load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD_REPORT = load_module(
    "scene_build_report",
    SKILL_ROOT / "scripts" / "build_report.py",
)
VALIDATE_DATA = load_module(
    "scene_validate_report_data",
    SKILL_ROOT / "scripts" / "validate_report_data.py",
)
VALIDATE_HTML = load_module(
    "scene_validate_report",
    SKILL_ROOT / "scripts" / "validate_report.py",
)


class SceneExplanationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.base = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.template = TEMPLATE.read_text(encoding="utf-8")

    def make_scene(self, scene_type: str) -> dict[str, object]:
        return {
            "type": scene_type,
            "provenance": "inferred",
            "title": f"{scene_type} example",
            "summary": "A plain scene that explains the main working relationship.",
            "fit_reason": "Two separate Skill passages support this working pattern.",
            "actors": [
                {
                    "id": "guide",
                    "plain_name": "协调员",
                    "technical_name": "orchestrator agent",
                    "responsibility": "组织工作并交付结果。",
                    "evidence_ids": ["ev-resolve"],
                }
            ],
            "events": [
                {
                    "index": 1,
                    "actor_id": "guide",
                    "plain_action": "确认任务范围",
                    "technical_action": "scope resolution",
                    "input": "用户的请求",
                    "output": "明确的任务边界",
                    "state": "planned",
                    "evidence_ids": ["ev-resolve"],
                },
                {
                    "index": 2,
                    "actor_id": "guide",
                    "plain_action": "检查输入是否安全",
                    "technical_action": "constrained extraction",
                    "input": "上传内容",
                    "output": "可安全读取的文件",
                    "state": "completed",
                    "evidence_ids": ["ev-safe-zip"],
                },
            ],
            "artifacts": [
                {
                    "name": "分析结果",
                    "role": "final_output",
                    "evidence_ids": ["ev-safe-zip"],
                }
            ],
        }

    def report_with_scene(self, scene_type: str) -> dict[str, object]:
        report = copy.deepcopy(self.base)
        report["scene_explanation"] = self.make_scene(scene_type)
        return report

    def render_scene(self, scene: dict[str, object]) -> str:
        return BUILD_REPORT.render_scene_explanation(
            scene,
            BUILD_REPORT.labels("zh-CN"),
            {
                "ev-resolve": 1,
                "ev-safe-zip": 2,
            },
        )

    def test_all_six_scene_types_validate_and_render(self) -> None:
        for scene_type in SCENE_TYPES:
            with self.subTest(scene_type=scene_type):
                report = self.report_with_scene(scene_type)
                data_result = VALIDATE_DATA.validate(report, None)
                self.assertTrue(data_result["ok"], data_result["errors"])

                rendered = BUILD_REPORT.render(
                    BUILD_REPORT.validate_report(report),
                    self.template,
                )
                self.assertIn(f'data-scene-type="{scene_type}"', rendered)
                self.assertIn("data-explainable-term", rendered)
                self.assertIn("data-term-description", rendered)
                self.assertEqual(rendered.count('role="tooltip"'), 1)
                self.assertIn("workflow-full", rendered)

                with tempfile.TemporaryDirectory() as raw:
                    html_path = Path(raw) / "report.html"
                    html_path.write_text(rendered, encoding="utf-8")
                    html_result = VALIDATE_HTML.validate(html_path, 3_000_000)
                self.assertTrue(html_result["ok"], html_result["errors"])

    def test_plain_scene_roles_and_actions_are_not_tooltips(self) -> None:
        rendered = self.render_scene(self.make_scene("guided_interview"))

        self.assertIn("协调员", rendered)
        self.assertIn("确认任务范围", rendered)
        self.assertNotIn("data-explainable-term", rendered)
        self.assertNotIn("orchestrator agent", rendered)
        self.assertNotIn("scope resolution", rendered)

    def test_technical_names_require_explicit_opt_in(self) -> None:
        scene = self.make_scene("guided_interview")
        actors = scene["actors"]
        events = scene["events"]
        assert isinstance(actors, list)
        assert isinstance(events, list)
        actors[0]["explain_technical_name"] = True
        events[0]["explain_technical_action"] = True

        rendered = self.render_scene(scene)

        self.assertIn("data-explainable-term", rendered)
        self.assertIn("orchestrator agent", rendered)
        self.assertIn("scope resolution", rendered)
        self.assertNotIn("constrained extraction", rendered)

    def test_technical_name_flags_must_be_booleans(self) -> None:
        report = self.report_with_scene("guided_interview")
        scene = report["scene_explanation"]
        assert isinstance(scene, dict)
        actors = scene["actors"]
        events = scene["events"]
        assert isinstance(actors, list)
        assert isinstance(events, list)
        actors[0]["explain_technical_name"] = "yes"
        events[0]["explain_technical_action"] = 1

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("explain_technical_name must be a boolean" in error for error in result["errors"]),
            result["errors"],
        )
        self.assertTrue(
            any("explain_technical_action must be a boolean" in error for error in result["errors"]),
            result["errors"],
        )

    def test_enabled_technical_name_flags_need_exact_names(self) -> None:
        report = self.report_with_scene("guided_interview")
        scene = report["scene_explanation"]
        assert isinstance(scene, dict)
        actors = scene["actors"]
        events = scene["events"]
        assert isinstance(actors, list)
        assert isinstance(events, list)
        actors[0]["technical_name"] = ""
        actors[0]["explain_technical_name"] = True
        events[0]["technical_action"] = ""
        events[0]["explain_technical_action"] = True

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("needs a non-empty technical_name" in error for error in result["errors"]),
            result["errors"],
        )
        self.assertTrue(
            any("needs a non-empty technical_action" in error for error in result["errors"]),
            result["errors"],
        )

    def test_guided_interview_uses_asymmetric_dialogue_bubbles(self) -> None:
        rendered = self.render_scene(self.make_scene("guided_interview"))

        self.assertIn('class="scene-interview-question"', rendered)
        self.assertIn('class="scene-interview-answer"', rendered)
        self.assertIn("这一步得到", rendered)
        self.assertIn("max-width: 62%", self.template)
        self.assertIn("max-width: 78%", self.template)
        self.assertIn("max-width: 84%", self.template)
        self.assertIn("max-width: 92%", self.template)

    def test_guided_interview_marks_playback_sequence(self) -> None:
        rendered = self.render_scene(self.make_scene("guided_interview"))

        self.assertIn("data-scene-playback", rendered)
        self.assertIn("data-scene-replay", rendered)
        self.assertEqual(rendered.count("data-scene-exchange="), 2)
        self.assertEqual(rendered.count('data-scene-message="question"'), 2)
        self.assertEqual(rendered.count('data-scene-message="answer"'), 2)
        self.assertEqual(rendered.count("data-scene-collected-item"), 2)
        for index in (1, 2):
            self.assertIn(f'data-scene-exchange="{index}"', rendered)
            self.assertIn(f'data-scene-index="{index}"', rendered)

    def test_other_scenes_do_not_render_playback_controls(self) -> None:
        for scene_type in set(SCENE_TYPES) - {"guided_interview"}:
            with self.subTest(scene_type=scene_type):
                rendered = self.render_scene(self.make_scene(scene_type))
                self.assertNotIn("data-scene-playback", rendered)
                self.assertNotIn("data-scene-replay", rendered)

    def test_template_contains_guided_interview_playback_controller(self) -> None:
        self.assertIn("[data-scene-playback]", self.template)
        self.assertIn("[data-scene-replay]", self.template)
        self.assertIn("data-scene-collected-item", self.template)
        self.assertIn("playbackTimers", self.template)
        self.assertIn("IntersectionObserver", self.template)
        self.assertIn("prefers-reduced-motion: reduce", self.template)
        self.assertNotIn('window.addEventListener("scroll"', self.template)

    def test_small_screen_navigation_uses_left_drawer(self) -> None:
        self.assertIn('id="report-directory"', self.template)
        self.assertIn("data-nav-launch", self.template)
        self.assertIn('aria-controls="report-directory"', self.template)
        self.assertIn("data-nav-backdrop", self.template)
        self.assertIn("mobileNavMedia", self.template)
        self.assertIn("nav-drawer-open", self.template)
        self.assertIn("backdrop-filter: blur(5px)", self.template)
        self.assertNotIn(
            ".chapter-nav ol {\n        display: flex;\n        gap: 8px;\n        overflow-x: auto;",
            self.template,
        )

    def test_small_screen_navigation_fades_at_bottom(self) -> None:
        self.assertIn("--drawer-fade-size: 72px", self.template)
        self.assertIn("-webkit-mask-image: linear-gradient(", self.template)
        self.assertIn("mask-image: linear-gradient(", self.template)
        self.assertIn("padding: 18px 16px 96px", self.template)
        self.assertIn("scroll-padding-bottom: calc(var(--drawer-fade-size) + 24px)", self.template)
        self.assertIn("prefers-reduced-transparency: reduce", self.template)
        self.assertIn("-webkit-mask-image: none", self.template)
        self.assertIn("mask-image: none", self.template)

    def test_first_use_follows_workflow_in_navigation_and_report(self) -> None:
        nav = self.template.split('<ol id="report-chapters">', 1)[1].split("</ol>", 1)[0]
        report = self.template.split('<main id="report">', 1)[1].split("</main>", 1)[0]
        expected_order = ("summary", "problem", "triggers", "workflow", "first-use", "components")

        nav_positions = [nav.index(f'href="#{chapter}"') for chapter in expected_order]
        report_positions = [report.index(f'id="{chapter}"') for chapter in expected_order]

        self.assertEqual(nav_positions, sorted(nav_positions))
        self.assertEqual(report_positions, sorted(report_positions))

    def test_old_report_without_scene_remains_valid(self) -> None:
        report = copy.deepcopy(self.base)
        report.pop("scene_explanation", None)
        result = VALIDATE_DATA.validate(report, None)
        self.assertTrue(result["ok"], result["errors"])
        rendered = BUILD_REPORT.render(
            BUILD_REPORT.validate_report(report),
            self.template,
        )
        self.assertNotIn("data-scene-explanation", rendered)
        self.assertNotIn('class="workflow-full"', rendered)

    def test_condition_routing_scene_is_rejected(self) -> None:
        report = self.report_with_scene("condition_routing")
        result = VALIDATE_DATA.validate(report, None)
        self.assertFalse(result["ok"])
        self.assertTrue(
            any("scene_explanation.type" in error for error in result["errors"]),
            result["errors"],
        )

    def test_unknown_actor_and_non_continuous_events_are_rejected(self) -> None:
        report = self.report_with_scene("collaboration_chat")
        scene = report["scene_explanation"]
        assert isinstance(scene, dict)
        events = scene["events"]
        assert isinstance(events, list)
        events[0]["actor_id"] = "missing"
        events[1]["index"] = 4

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("unknown actor" in error for error in result["errors"]),
            result["errors"],
        )
        self.assertTrue(
            any("continuous from one" in error for error in result["errors"]),
            result["errors"],
        )

    def test_executed_scene_requires_runtime_validation(self) -> None:
        report = self.report_with_scene("sequential_pipeline")
        scene = report["scene_explanation"]
        assert isinstance(scene, dict)
        scene["provenance"] = "executed"

        result = VALIDATE_DATA.validate(report, None)

        self.assertFalse(result["ok"])
        self.assertTrue(
            any("executed scene explanations require" in error for error in result["errors"]),
            result["errors"],
        )

    def test_scene_text_is_html_escaped(self) -> None:
        report = self.report_with_scene("sequential_pipeline")
        scene = report["scene_explanation"]
        assert isinstance(scene, dict)
        events = scene["events"]
        assert isinstance(events, list)
        events[0]["plain_action"] = "<script>alert(1)</script>"

        rendered = BUILD_REPORT.render(
            BUILD_REPORT.validate_report(report),
            self.template,
        )

        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)


if __name__ == "__main__":
    unittest.main()
