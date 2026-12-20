# SPDX-License-Identifier: MIT
"""Renderer contracts, not visual-quality scores."""
import math
import unittest

from PIL import Image, ImageChops

from src.bubble_renderer import BubbleLayoutError, render_bubbles


class EditorialLetteringTests(unittest.TestCase):
    def test_tail_attachment_is_slender_and_reaches_speaker(self):
        from src.editorial_lettering import _outline

        tip = (250, 350)
        points = _outline((100, 100, 400, 280), "normal", tip)
        self.assertLess(math.dist(points[0], points[160]), 24)
        self.assertIn(tip, points)

    def test_curve_overlay_preserves_source_and_distant_art(self):
        source = Image.new("RGB", (800, 600), "#597a83")
        before = source.tobytes()
        result = render_bubbles(
            source,
            [
                {
                    "style": "editorial",
                    "type": "normal",
                    "text": "너부터.",
                    "box": [0.10, 0.10, 0.30, 0.20],
                    "tail": [0.48, 0.34],
                    "font_size": 30,
                }
            ],
            min_font_size=24,
        )
        self.assertEqual(source.tobytes(), before)
        self.assertEqual(result.size, source.size)
        self.assertIsNotNone(ImageChops.difference(result, source).getbbox())
        self.assertEqual(
            result.crop((600, 450, 800, 600)).tobytes(),
            source.crop((600, 450, 800, 600)).tobytes(),
        )

    def test_text_overflow_and_mixed_modes_fail_instead_of_publishing_bad_art(self):
        source = Image.new("RGB", (800, 600), "white")
        entry = {"style": "editorial", "type": "normal", "text": "너부터.", "box": [0.1, 0.1, 0.3, 0.2], "font_size": 30}
        with self.assertRaises(BubbleLayoutError):
            render_bubbles(source, [{**entry, "text": "긴 대사" * 100}], min_font_size=24)
        with self.assertRaises(BubbleLayoutError):
            render_bubbles(source, [entry, {"text": "다른 형식"}], min_font_size=24)

    def test_tail_and_sfx_validate_before_returning_output(self):
        source = Image.new("RGB", (800, 600), "white")
        with self.assertRaises(BubbleLayoutError):
            render_bubbles(
                source,
                [{"style": "editorial", "text": "응", "box": [0.1, 0.1, 0.3, 0.2], "tail": [0.2, 0.2], "font_size": 30}],
                min_font_size=24,
            )
        for bad_sfx in (
            {"angle": float("nan")},
            {"tracking": float("inf")},
            {"halo": True},
            {"line_width": -1},
        ):
            with self.subTest(bad_sfx=bad_sfx), self.assertRaises(BubbleLayoutError):
                render_bubbles(
                    source,
                    [{"style": "editorial", "type": "sfx" if "line_width" not in bad_sfx else "normal",
                      "text": "톡", "box": [0.1, 0.1, 0.3, 0.2], "font_size": 30, **bad_sfx}],
                    min_font_size=24,
                )

    def test_transparency_and_angled_sfx(self):
        source = Image.new("RGBA", (800, 600), (0, 0, 0, 0))
        result = render_bubbles(
            source,
            [{"style": "editorial", "type": "sfx", "text": "톡", "box": [0.1, 0.1, 0.4, 0.3], "angle": 12, "font_size": 42}],
            min_font_size=24,
        )
        self.assertEqual(result.mode, "RGBA")
        self.assertEqual(result.getpixel((799, 599))[3], 0)
        self.assertIsNotNone(result.getbbox())


if __name__ == "__main__":
    unittest.main()
