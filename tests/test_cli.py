# SPDX-License-Identifier: MIT
"""Unified CLI, workspace scaffolding, offline font check, and review viewer tests."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.ai_notice import _render_review_html
from src.cli import init_workspace, main
from src.factory import prepare_job
from tools import setup_open_fonts


class UnifiedCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="cli-test-", dir=Path(__file__).resolve().parents[1])
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_help_and_unknown_command_exit_cleanly(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["--help"]), 0)
        self.assertIn("toon-lab <command>", out.getvalue())
        self.assertIn("init", out.getvalue())

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(main(["not-a-real-command"]), 2)
        self.assertIn("unknown command", err.getvalue())

    def test_init_scaffolds_valid_preparable_workspace_and_refuses_overwrite(self):
        target = self.root / "episode-one"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(
                [
                    "init",
                    str(target),
                    "--title",
                    "테스트 화",
                    "--cuts",
                    "3",
                    "--character",
                    "mina=short dark hair, green jacket",
                ]
            )
        self.assertEqual(code, 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["status"], "initialized")
        self.assertTrue((target / "episode.json").is_file())
        self.assertTrue((target / "characters.json").is_file())
        self.assertTrue((target / "evidence.md").is_file())
        self.assertTrue((target / "workflow.template.json").is_file())

        # Template workflow must keep an explicit hold so it never fakes review approval.
        workflow = json.loads((target / "workflow.template.json").read_text(encoding="utf-8"))
        self.assertTrue(workflow["holds"])

        # Scaffolded episode + characters must immediately pass factory prepare.
        job = prepare_job(target / "episode.json", target / "job", target / "characters.json")
        self.assertEqual(len(job["cuts"]), 3)
        self.assertEqual(job["generation_input_mode"], "text_only")

        with self.assertRaises(FileExistsError):
            init_workspace(target)

    def test_init_rejects_invalid_character_and_cut_counts(self):
        for argv in (
            ["init", str(self.root / "bad1"), "--cuts", "0"],
            ["init", str(self.root / "bad2"), "--character", "missing-equals"],
            ["init", str(self.root / "bad3"), "--character", "bad id=desc"],
        ):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exited:
                    main(argv)
                self.assertEqual(exited.exception.code, 2)

    def test_setup_fonts_check_reports_missing_and_verified_without_network(self):
        empty_dir = self.root / "fonts"
        empty_dir.mkdir()
        out = io.StringIO()
        with patch.object(setup_open_fonts, "FONT_DIR", empty_dir), contextlib.redirect_stdout(out):
            code = main(["setup-fonts", "--check"])
        self.assertEqual(code, 1)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["status"], "incomplete")
        self.assertTrue(all(status == "missing" for status in payload["files"].values()))

    def test_review_html_escapes_title_and_exposes_viewport_and_guide_controls(self):
        markup = _render_review_html(
            '<script>alert("x")</script>',
            [{"path": "slice_001.png", "y": 0, "height": 1200}],
            width=800,
            total_height=1200,
        )
        self.assertNotIn('<script>alert("x")</script>', markup)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", markup)
        self.assertIn('data-width="390"', markup)
        self.assertIn('data-width="800"', markup)
        self.assertIn('id="toggle-guides"', markup)
        self.assertIn('src="slice_001.png"', markup)
        self.assertNotIn("http://", markup)
        self.assertNotIn("https://", markup)


if __name__ == "__main__":
    unittest.main()
