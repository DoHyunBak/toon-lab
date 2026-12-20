# SPDX-License-Identifier: MIT
"""Synthetic tests for editorial B/C measurement, layout scaffolding, and post-art sync."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageChops

from src.bubble_renderer import BubbleLayoutError, render_bubbles
from src.cli import main
from src.factory import import_cut, prepare_job
from src.layout_scaffold import measure_dialogue_entry, scaffold_layout_from_job, sync_layout_file
from src.workflow_policy import VERSION, adopt_workflow
from tools.build_layout_job import build_layout_job


REPO = Path(__file__).resolve().parents[1]


def _save(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class LayoutScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="scaffold-test-", dir=REPO)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.job = self.root / "job"
        self.manuscript = self.root / "episode.json"
        _save(
            self.manuscript,
            {
                "title": "Synthetic Scaffold Test",
                "generation_input_mode": "text_only",
                "cuts": [
                    {
                        "id": "cut_001",
                        "description": "A simple blue square scene",
                        "characters": [],
                        "dialogue": [
                            {"speaker": "a", "text": "첫 줄 그리고 둘째 줄.", "type": "normal", "position": "top-left"},
                            {"speaker": "", "text": "톡톡", "type": "sfx", "position": "bottom-right"},
                        ],
                    }
                ],
            },
        )
        prepare_job(self.manuscript, self.job)
        evidence = self.root / "evidence.md"
        evidence.write_text("Synthetic local unit test only.", encoding="utf-8")
        policy = self.root / "workflow.json"
        _save(
            policy,
            {
                "version": VERSION,
                "legal_review_trigger": "workflow_changes_or_rights_reports",
                "reviewer": "Synthetic unit test",
                "rights_basis": "Locally drawn test pixels",
                "license_conditions": "No external artwork",
                "permitted_external_processing": "None",
                "review_scope": "Synthetic test only",
                "holds": [],
                "evidence": [{"path": str(evidence), "sha256": _sha(evidence)}],
            },
        )
        self.assertEqual(adopt_workflow(self.job, policy)["status"], "reviewed")
        art = self.root / "synthetic.png"
        Image.new("RGB", (800, 1000), (36, 54, 72)).save(art)
        import_cut(self.job, "cut_001", art, self.job / "prompts/cut_001.txt", used_reference_ids=[])

    def test_measure_dialogue_entry_covers_balloons_narration_sfx_and_errors(self):
        b = measure_dialogue_entry("안녕하세요", kind="normal", variant="B", font_size=28, canvas_width=800, panel_height=1000)
        c = measure_dialogue_entry("안녕하세요", kind="normal", variant="C", font_size=28, canvas_width=800, panel_height=1000)
        self.assertGreater(c["width"], b["width"])
        self.assertGreater(c["height"], b["height"])
        self.assertEqual(len(b["normalized_size"]), 2)

        narration = measure_dialogue_entry("짧은 설명.", kind="narration", font_size=26, canvas_width=800)
        self.assertIsNone(narration["variant"])
        self.assertEqual(narration["width"] % 4, 0)

        sfx = measure_dialogue_entry("탁", kind="sfx", font_size=40, angle=-8, halo=2.5, canvas_width=800)
        self.assertEqual(sfx["weight"], "bold")
        self.assertIsNone(sfx["variant"])

        with self.assertRaises(ValueError):
            measure_dialogue_entry("가\n나", kind="sfx")
        with self.assertRaises(ValueError):
            measure_dialogue_entry("빈 줄", kind="unknown")

    def test_scaffold_sync_with_header_and_build_layout_job_end_to_end(self):
        layout_path = self.root / "layout.json"
        scaffold = scaffold_layout_from_job(self.job, layout_path, canvas_width=800, font_size=28)
        self.assertEqual(scaffold["status"], "scaffolded")
        self.assertEqual(scaffold["panels_missing_protected_boxes"], ["cut_001"])

        # Add post-art editorial line break, header_height, protected boxes, and tail.
        data = _read(layout_path)
        panel = data["panels"][0]
        panel["header_height"] = 60
        panel["edge_safe_box"] = [0.2, 0.3, 0.6, 0.5]
        panel["dialogue"][0]["text"] = "첫 줄\n그리고 둘째 줄."
        panel["dialogue"][0]["art_anchor"] = [0.04, 0.04]
        panel["dialogue"][0]["tail"] = [0.35, 0.32]
        panel["dialogue"][0]["protected_art_boxes"] = [[0.2, 0.45, 0.5, 0.4]]
        panel["dialogue"][1]["protected_art_boxes"] = [[0.2, 0.45, 0.5, 0.4]]
        panel["dialogue"][1]["art_anchor"] = [0.72, 0.85]
        _save(layout_path, data)

        updated = sync_layout_file(self.job, layout_path)
        self.assertEqual(updated["status"], "updated")
        self.assertEqual(updated["panels_missing_protected_boxes"], [])
        synced = _read(layout_path)
        self.assertEqual(synced["panels"][0]["old_geometry"]["top"], 60)
        self.assertEqual(synced["panels"][0]["old_geometry"]["canvas_height"], 1060)

        out_dir = self.root / "layout_out"
        manifest = build_layout_job(self.job, layout_path, out_dir)
        self.assertTrue(manifest.is_file())
        self.assertTrue((out_dir / "viewport_qa/viewport_001.png").is_file())

    def test_build_layout_job_still_rejects_altered_manuscript_fields(self):
        layout_path = self.root / "layout.json"
        scaffold_layout_from_job(self.job, layout_path, canvas_width=800, font_size=28)
        base = _read(layout_path)
        mutations = [
            lambda d: d["panels"][0]["dialogue"][0].__setitem__("text", "다른 대사로 수정."),
            lambda d: d["panels"][0]["dialogue"][0].__setitem__("speaker", "b"),
            lambda d: d["panels"][0]["dialogue"][0].__setitem__("type", "thought"),
            lambda d: d["panels"][0]["dialogue"].pop(),
            lambda d: d["panels"][0]["dialogue"][0].__setitem__("unexpected_key", "nope"),
            lambda d: d["panels"][0].__setitem__("description", "changed description"),
        ]
        for index, mutate in enumerate(mutations):
            with self.subTest(case=index):
                altered = json.loads(json.dumps(base))
                mutate(altered)
                target = self.root / f"bad_{index}.json"
                _save(target, altered)
                with self.assertRaisesRegex(ValueError, "differs from current manuscript"):
                    build_layout_job(self.job, target, self.root / f"out_{index}")

    def test_half_pixel_bc_snap_and_thought_dot_visibility(self):
        measured = measure_dialogue_entry("안녕\n하세요", kind="thought", variant="B", font_size=28, canvas_width=800)
        w, h = 800, 1000
        # Exact normalized ratio passes even when edge rounding introduces <=1px diff.
        norm_w = measured["width"] / w
        norm_h = measured["height"] / h
        source = Image.new("RGB", (w, h), (20, 30, 45))
        rendered = render_bubbles(
            source,
            [
                {
                    "style": "editorial",
                    "type": "thought",
                    "balloon_variant": "B",
                    "text": "안녕\n하세요",
                    "font_size": 28,
                    "box": [0.4004, 0.2504, norm_w, norm_h],
                    "tail": [0.22, 0.20],
                }
            ],
            min_font_size=20,
        )
        # Verify thought dots actually draw bright/dark pixels along the tail path outside the oval.
        diff = ImageChops.difference(rendered, source).crop((150, 180, 320, 320))
        self.assertIsNotNone(diff.getbbox())

        # A real 2px authored size error must still raise BubbleLayoutError.
        with self.assertRaisesRegex(BubbleLayoutError, "measured dimensions"):
            render_bubbles(
                source,
                [
                    {
                        "style": "editorial",
                        "type": "thought",
                        "balloon_variant": "B",
                        "text": "안녕\n하세요",
                        "font_size": 28,
                        "box": [0.4, 0.25, (measured["width"] + 4) / w, norm_h],
                    }
                ],
                min_font_size=20,
            )

    def test_cli_hash_file_measure_balloon_and_layout_plan(self):
        sample = self.root / "note.txt"
        sample.write_text("hello", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["hash-file", str(sample)]), 0)
        self.assertEqual(json.loads(out.getvalue())["sha256"], _sha(sample))

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["measure-balloon", "하나\\n둘", "--type", "normal", "--variant", "B", "--font-size", "28"]), 0)
        self.assertGreater(json.loads(out.getvalue())["width"], 100)

        layout_path = self.root / "cli_layout.json"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["layout-plan", str(self.job), "--output", str(layout_path)]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "scaffolded")

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["layout-plan", str(self.job), "--update", str(layout_path)]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "updated")


if __name__ == "__main__":
    unittest.main()
