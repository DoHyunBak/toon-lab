# SPDX-License-Identifier: MIT
"""Authored clue layer and artwork-anchored balloon geometry tests."""
import math
import unittest

from PIL import Image

from src.layout_composer import composite_clue_marks, rebase_lettering


class AuthoredClueTests(unittest.TestCase):
    def test_river_layer_renders_all_89_discs_and_preserves_base(self):
        source = Image.new("RGB", (500, 400), (20, 30, 40))
        before = source.tobytes()
        points = [{"x": 0.08 + (i % 10) * 0.09, "y": 0.08 + (i // 10) * 0.10, "radius": 0.022, "on": i < 20} for i in range(89)]
        result = composite_clue_marks(source, {"kind": "controlled_lights", "symbol": "river", "source_count": 89, "points": points})
        self.assertEqual(source.tobytes(), before)
        for point in points:
            x, y = round(point["x"] * 500), round(point["y"] * 400)
            self.assertNotEqual(result.getpixel((x, y)), (20, 30, 40, 255))
        self.assertEqual(sum(point["on"] for point in points), 20)
        with self.assertRaisesRegex(ValueError, "count"):
            composite_clue_marks(source, {"kind": "controlled_lights", "symbol": "river", "source_count": 89, "points": points[:-1]})

    def test_thirty_separate_cores_and_one_dark_state_preserve_source(self):
        source = Image.new("RGB", (300, 200), (0, 0, 0))
        before = source.tobytes()
        points = [
            {"x": 0.5 + 0.4 * math.cos(i * math.tau / 30), "y": 0.5 + 0.35 * math.sin(i * math.tau / 30), "radius": 0.008, "on": True}
            for i in range(30)
        ]
        marks = {"kind": "controlled_lights", "source_count": 30, "points": points}

        def cores(image):
            pixels = image.convert("RGB")
            remaining = {(x, y) for y in range(200) for x in range(300) if pixels.getpixel((x, y)) == (255, 239, 198)}
            count = 0
            while remaining:
                count += 1
                todo = [remaining.pop()]
                while todo:
                    x, y = todo.pop()
                    for neighbor in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if neighbor in remaining:
                            remaining.remove(neighbor)
                            todo.append(neighbor)
            return count

        result = composite_clue_marks(source, marks)
        self.assertEqual(cores(result), 30)
        self.assertEqual(source.tobytes(), before)
        self.assertEqual(result.getpixel((150, 100)), (0, 0, 0, 255))
        points[0]["on"] = False
        self.assertEqual(cores(composite_clue_marks(source, marks)), 29)
        self.assertEqual(source.tobytes(), before)

    def test_count_overlap_and_bounds_fail_instead_of_silent_clue_loss(self):
        source = Image.new("RGB", (300, 200))
        point = {"x": 0.5, "y": 0.5, "radius": 0.02, "on": True}
        with self.assertRaisesRegex(ValueError, "count"):
            composite_clue_marks(source, {"kind": "controlled_lights", "source_count": 30, "points": [point]})
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            composite_clue_marks(source, {"kind": "controlled_lights", "source_count": 2, "points": [point, point]})
        with self.assertRaisesRegex(ValueError, "outside"):
            composite_clue_marks(source, {"kind": "controlled_lights", "source_count": 1, "points": [{**point, "x": 0}]})


class ArtworkBalloonTests(unittest.TestCase):
    def setUp(self):
        self.old = {"x": 0, "top": 100, "art_width": 800, "art_height": 500}
        self.new = {"x": 100, "top": 20, "art_width": 600, "art_height": 375}
        self.entry = {
            "type": "normal",
            "box": [0, 0, 0.25, 0.1],
            "font_size": 32,
            "art_anchor": [0.5, 0.1],
            "protected_art_boxes": [[0, 0, 0.4, 1]],
        }

    def apply(self, entry):
        return rebase_lettering([entry], self.old, self.new, 600, 450)[0]

    def test_position_tracks_art_but_type_and_body_stay_fixed(self):
        result = self.apply(self.entry)
        self.assertAlmostEqual(result["box"][0] * 800, 400)
        self.assertAlmostEqual(result["box"][1] * 450, 57.5)
        self.assertAlmostEqual(result["box"][2] * 800, 200)
        self.assertAlmostEqual(result["box"][3] * 450, 60)
        self.assertEqual(result["font_size"], 32)

    def test_protected_subject_is_rejected(self):
        self.entry["art_anchor"] = [0.1, 0.1]
        with self.assertRaisesRegex(ValueError, "protected"):
            self.apply(self.entry)

    def test_overflow_is_rejected_instead_of_shrinking(self):
        self.entry["art_anchor"] = [1, 1]
        with self.assertRaisesRegex(ValueError, "outside"):
            self.apply(self.entry)

    def test_legacy_authored_body_stays_unchanged(self):
        self.entry.pop("art_anchor")
        self.entry["body_placement"] = "authored"
        self.assertEqual(self.apply(self.entry)["box"][0], 0)


if __name__ == "__main__":
    unittest.main()
