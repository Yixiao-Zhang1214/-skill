#!/usr/bin/env python3
"""Regression tests for safe Skill ZIP extraction."""

from __future__ import annotations

import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "outputs" / "explain-skill" / "scripts" / "extract_skill_zip.py"


class ExtractSkillZipTests(unittest.TestCase):
    def run_extract(
        self, archive: Path, destination: Path, *extra: str
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(archive), str(destination), *extra],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_extracts_regular_skill(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            archive = base / "skill.zip"
            destination = base / "unpacked"
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as handle:
                handle.writestr("SKILL.md", "---\nname: example\n---\n")
                handle.writestr("references/guide.md", "# Guide\n")

            result = self.run_extract(archive, destination)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((destination / "SKILL.md").is_file())
            self.assertEqual(
                (destination / "references" / "guide.md").read_text(encoding="utf-8"),
                "# Guide\n",
            )

    def test_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            archive = base / "traversal.zip"
            destination = base / "unpacked"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("../outside.txt", "unsafe")

            result = self.run_extract(archive, destination)

            self.assertEqual(result.returncode, 2)
            self.assertIn("escapes", result.stderr)
            self.assertFalse(destination.exists())
            self.assertFalse((base / "outside.txt").exists())

    def test_rejects_absolute_and_backslash_paths(self) -> None:
        for member in ("/tmp/outside.txt", "folder\\outside.txt", "C:/outside.txt"):
            with self.subTest(member=member), tempfile.TemporaryDirectory() as raw:
                base = Path(raw)
                archive = base / "absolute.zip"
                with zipfile.ZipFile(archive, "w") as handle:
                    handle.writestr(member, "unsafe")
                result = self.run_extract(archive, base / "unpacked")
                self.assertEqual(result.returncode, 2)

    def test_rejects_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            archive = base / "symlink.zip"
            link = zipfile.ZipInfo("linked")
            link.create_system = 3
            link.external_attr = (stat.S_IFLNK | 0o777) << 16
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr(link, "../outside")

            result = self.run_extract(archive, base / "unpacked")

            self.assertEqual(result.returncode, 2)
            self.assertIn("link or special file", result.stderr)

    def test_rejects_resource_limit_violations(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            archive = base / "limits.zip"
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as handle:
                handle.writestr("one.txt", "A" * 200_000)
                handle.writestr("two.txt", "B")

            count_result = self.run_extract(
                archive,
                base / "count",
                "--max-files",
                "1",
                "--max-compression-ratio",
                "10000",
            )
            ratio_result = self.run_extract(
                archive,
                base / "ratio",
                "--max-compression-ratio",
                "2",
            )

            self.assertEqual(count_result.returncode, 2)
            self.assertIn("file-count limit", count_result.stderr)
            self.assertEqual(ratio_result.returncode, 2)
            self.assertIn("compression-ratio limit", ratio_result.stderr)

    def test_requires_a_new_destination(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            archive = base / "skill.zip"
            destination = base / "unpacked"
            destination.mkdir()
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("SKILL.md", "# Example\n")

            result = self.run_extract(archive, destination)

            self.assertEqual(result.returncode, 2)
            self.assertIn("must not already exist", result.stderr)


if __name__ == "__main__":
    unittest.main()
