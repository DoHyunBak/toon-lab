# SPDX-License-Identifier: MIT
"""Semantic contracts and rendering invariants; never an automatic aesthetic score."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from src.layout_composer import compose_panel, geometric_qa, rebase_lettering
from src.layout_policy import compile_layout


def panel(cid="p", **kw):
    item = {
        "id": cid,
        "role": "emotion",
        "time_layer": "present",
        "source_width": 800,
        "source_height": 500,
        "header_height": 100,
        "footer_height": 0,
        "link_after": "beat",
        "edge_safe_box": [0.1, 0.1, 0.8, 0.8],
    }
    item.update(kw)
    return item


class PolicyTests(unittest.TestCase):
    def test_renaming_panels_does_not_change_design(self):
        a = compile_layout([panel("alpha")])["panels"][0]
        b = compile_layout([panel("beta")])["panels"][0]
        for key in ("art_width", "art_height", "edge", "gap_after", "paper"):
            self.assertEqual(a[key], b[key])

    def test_no_universal_black_frame(self):
        decision = compile_layout([panel()])["panels"][0]
        self.assertEqual(decision["rule_width"], 0)
        self.assertEqual(decision["edge"], "none")

    def test_explicit_contact_rule(self):
        decision = compile_layout([panel(role="impact", emphasis="contact")])["panels"][0]
        self.assertGreater(decision["rule_width"], 0)

    def test_memory_entry_and_return(self):
        decisions = compile_layout([panel("a"), panel("b", time_layer="memory", memory_group="childhood"), panel("c")])["panels"]
        self.assertEqual(decisions[0]["transition_after"], "memory_enter")
        self.assertEqual(decisions[1]["transition_after"], "memory_exit")
        self.assertEqual(decisions[1]["edge"], "soft")
        self.assertEqual(decisions[0]["gap_gradient_after"][1], decisions[1]["paper"])

    def test_memory_can_explicitly_disable_fade_for_boundary_art(self):
        decisions = compile_layout(
            [panel("a"), panel("b", time_layer="memory", memory_group="m", edge_safe_box=[0, 0, 1, 1]), panel("c")],
            {"memory_edge_ratio": 0},
        )["panels"]
        self.assertEqual(decisions[0]["transition_after"], "memory_enter")
        self.assertEqual(decisions[1]["transition_after"], "memory_exit")
        self.assertEqual(decisions[1]["warnings"], [])
        self.assertEqual(decisions[1]["edge_pixels"], 0)
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            source = Path(tmp) / "edge.png"
            Image.new("RGB", (800, 500), (30, 90, 150)).save(source)
            image = compose_panel(source, decisions[1])
            x, y = decisions[1]["x"], decisions[1]["top"]
            self.assertEqual(image.getpixel((x, y)), (30, 90, 150))
            self.assertEqual(
                image.getpixel((x + decisions[1]["art_width"] - 1, y + decisions[1]["art_height"] - 1)),
                (30, 90, 150),
            )

    def test_rejects_unclosed_memory(self):
        with self.assertRaisesRegex(ValueError, "Unclosed"):
            compile_layout([panel(time_layer="memory", memory_group="m")])

    def test_rejects_missing_duplicate_or_reordered_scenes(self):
        for panels, expected in (
            ([panel("a")], ["a", "b"]),
            ([panel("a"), panel("a")], None),
            ([panel("b"), panel("a")], ["a", "b"]),
        ):
            with self.assertRaises(ValueError):
                compile_layout(panels, expected_ids=expected)

    def test_rejects_unknown_semantics_and_invalid_numbers(self):
        for kw in (
            {"role": "random"},
            {"time_layer": "guess"},
            {"link_after": "random"},
            {"source_width": 0},
            {"source_height": float("nan")},
            {"role": "impact", "emphasis": "black_band"},
        ):
            with self.assertRaises(ValueError):
                compile_layout([panel(**kw)])

    def test_protects_critical_content_at_edge(self):
        decisions = compile_layout([panel("m", time_layer="memory", memory_group="m", edge_safe_box=[0, 0, 0.8, 0.8]), panel("p")])["panels"]
        self.assertEqual(decisions[0]["edge_pixels"], 0)
        self.assertTrue(decisions[0]["warnings"])

    def test_unknown_profile_option_does_not_silently_apply(self):
        with self.assertRaises(ValueError):
            compile_layout([panel()], {"black_frame_everywhere": True})

    def test_panel_id_cannot_escape_output_directory(self):
        with self.assertRaises(ValueError):
            compile_layout([panel("../../other")])

    def test_narrative_transition_is_not_same_as_action_gap(self):
        a = compile_layout([panel("a", link_after="continuous"), panel("b")])
        b = compile_layout([panel("a", link_after="scene_change"), panel("b")])
        self.assertGreater(b["panels"][0]["gap_after"], a["panels"][0]["gap_after"])

    def test_reveal_constraint_preserves_stopping_window(self):
        plan = compile_layout([panel("a"), panel("b", role="reveal", reveal_requires_scroll=True, reveal_after="a")])
        first = plan["panels"][0]
        view_h = 844 * 800 / 390
        self.assertGreaterEqual(first["height"] / 2 + first["gap_after"], view_h / 2)

    def test_missing_reveal_dependency_rejected(self):
        with self.assertRaises(ValueError):
            compile_layout([panel("a"), panel("b", reveal_requires_scroll=True, reveal_after="other")])

    def test_render_protects_interior_and_uses_configured_canvas(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            path = Path(tmp) / "source.png"
            Image.new("RGB", (800, 500), (30, 90, 150)).save(path)
            plan = compile_layout([panel("m", time_layer="memory", memory_group="m"), panel("n")], {"canvas_width": 400})
            decision = plan["panels"][0]
            image = compose_panel(path, decision)
            self.assertEqual(image.width, 400)
            self.assertEqual(
                image.getpixel((decision["x"] + decision["art_width"] // 2, decision["top"] + decision["art_height"] // 2)),
                (30, 90, 150),
            )
            self.assertNotEqual(image.getpixel((decision["x"], decision["top"])), (30, 90, 150))

    def test_lettering_rebased_without_font_shrink(self):
        old = {"art_width": 600, "art_height": 400, "x": 100, "top": 100}
        new = {"art_width": 700, "art_height": 467, "x": 50, "top": 100}
        entries = [{"text": "예시", "font_size": 32, "type": "normal", "box": [0.2, 0.02, 0.3, 0.12], "tail": [0.5, 0.20]}]
        rebased = rebase_lettering(entries, old, new, 500, 567)
        self.assertEqual(rebased[0]["font_size"], 32)
        self.assertAlmostEqual(rebased[0]["box"][2] * 800, 0.3 * 800)
        self.assertEqual(entries[0]["box"][1], 0.02)

    def test_transparent_art_uses_paper_instead_of_black(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            source = Path(tmp) / "transparent.png"
            Image.new("RGBA", (800, 500), (0, 0, 0, 0)).save(source)
            decision = compile_layout([panel()])["panels"][0]
            image = compose_panel(source, decision)
            self.assertEqual(image.getpixel((400, decision["top"] + 20)), (255, 255, 255))

    def test_authored_balloon_body_is_not_repositioned_by_tail(self):
        old = {"art_width": 800, "art_height": 400, "x": 0, "top": 200}
        new = {"art_width": 688, "art_height": 344, "x": 56, "top": 200}
        entries = [
            {
                "text": "맡아 주렴.",
                "type": "normal",
                "font_size": 34,
                "body_placement": "authored",
                "box": [0.52, 0.02, 0.37, 0.26],
                "tail": [0.45, 0.4],
            }
        ]
        result = rebase_lettering(entries, old, new, 600, 544)[0]
        self.assertAlmostEqual(result["box"][0], 0.52)
        self.assertAlmostEqual(result["box"][1] * 544, 0.02 * 600)
        self.assertAlmostEqual(result["tail"][0] * 800, 56 + 0.45 * 800 * 0.86)
        self.assertEqual(result["font_size"], 34)

    def test_geometry_reports_out_of_canvas_without_quality_claim(self):
        plan = compile_layout([panel()])
        qa = geometric_qa({"cuts": [{"id": "p", "dialogue": [{"box": [0.9, 0, 0.3, 0.2], "font_size": 32}]}]}, plan)
        self.assertEqual(qa["status"], "needs_review")
        self.assertEqual(qa["visual_quality"], "not_assessed")

    def test_failed_composition_does_not_publish_partial_episode(self):
        from tools.apply_layout_policy import run

        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            work = Path(tmp)
            image = work / "art.png"
            Image.new("RGB", (800, 400), "red").save(image)
            item = panel()
            item.update(
                source_image=str(image),
                old_geometry={"art_width": 800, "art_height": 500, "x": 0, "top": 0, "canvas_height": 500},
                dialogue=[],
            )
            source = work / "input.json"
            source.write_text(json.dumps({"expected_ids": ["p"], "panels": [item]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source dimensions changed"):
                run(source, work / "out", None)
            self.assertFalse((work / "out").exists())

    def test_cli_path_publishes_complete_manuscript_and_reports_only_geometry(self):
        from tools.apply_layout_policy import run

        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            work = Path(tmp)
            image = work / "art.png"
            Image.new("RGB", (800, 500), (30, 90, 150)).save(image)
            item = panel()
            item.update(
                source_image=str(image),
                old_geometry={"art_width": 800, "art_height": 500, "x": 0, "top": 0, "canvas_height": 500},
                dialogue=[],
            )
            source = work / "input.json"
            source.write_text(json.dumps({"expected_ids": ["p"], "panels": [item]}), encoding="utf-8")
            result = run(source, work / "out", None)
            self.assertTrue((work / "out/full_strip.png").is_file())
            self.assertTrue((work / "out/manifest.json").is_file())
            self.assertEqual(result["qa"]["status"], "geometry_passed")
            self.assertEqual(result["qa"]["visual_quality"], "not_assessed")


if __name__ == "__main__":
    unittest.main()
