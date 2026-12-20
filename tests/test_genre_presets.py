# SPDX-License-Identifier: MIT
"""Tests for anti-AI craft baseline, genre presets, starter JSON parity, and showcase pins."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src import cli, factory
from src.genre_presets import (
    ANTI_AI_CRAFT_BASELINE,
    BANNED_AI_BUZZWORDS,
    GENRE_PRESETS,
    anti_ai_prompt_block,
    get_genre,
    list_genres,
)
from tools import public_release

REPO_ROOT = Path(__file__).resolve().parents[1]
STARTER_DIR = REPO_ROOT / "docs" / "public" / "examples" / "genres"


class GenrePresetsTests(unittest.TestCase):
    def test_six_genres_have_no_banned_ai_buzzwords(self):
        expected = {
            "slice-of-life",
            "romance",
            "action-fantasy",
            "mystery-thriller",
            "sf-cyberpunk",
            "comedy",
        }
        self.assertEqual(set(GENRE_PRESETS), expected)
        for slug in expected:
            preset = get_genre(slug)
            self.assertEqual(preset["slug"], slug)
            block = anti_ai_prompt_block(slug).lower()
            self.assertIn(ANTI_AI_CRAFT_BASELINE.splitlines()[0].lower(), block)
            for word in BANNED_AI_BUZZWORDS:
                self.assertNotIn(word.lower(), block, f"{slug} contains banned buzzword: {word}")

    def test_starter_json_kits_match_genre_presets_exactly(self):
        found = {path.stem for path in STARTER_DIR.glob("*.json")}
        self.assertEqual(found, set(GENRE_PRESETS))
        for slug, preset in GENRE_PRESETS.items():
            kit = json.loads((STARTER_DIR / f"{slug}.json").read_text(encoding="utf-8"))
            self.assertEqual(kit["genre"], slug)
            self.assertTrue(kit["anti_ai_craft"])
            self.assertEqual(kit["style_guide"]["baseline"], ANTI_AI_CRAFT_BASELINE)
            self.assertEqual(kit["style_guide"]["genre_style"], preset["anti_ai_style_prompt"])
            self.assertEqual(kit["layout_profile"], preset["layout_profile"])
            self.assertEqual(kit["sfx_style"], preset["sfx_style"])
            self.assertEqual(kit["characters"], preset["characters"])
            self.assertEqual(kit["episode"], preset["episode"])

    def test_genres_cli_lists_all_presets(self):
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            code = cli.main(["genres"])
        self.assertEqual(code, 0)
        out = buf.getvalue()
        for item in list_genres():
            self.assertIn(item["slug"], out)
            self.assertIn(item["title"], out)

    def test_init_genre_and_prepare_injects_or_opts_out_anti_ai_craft(self):
        with tempfile.TemporaryDirectory(prefix="genre-test-") as tmp:
            root = Path(tmp)
            ws = root / "ep"
            with patch("sys.stdout", io.StringIO()):
                code = cli.main(["init", str(ws), "--genre", "romance"])
            self.assertEqual(code, 0)
            ep_path = ws / "episode.json"
            chars_path = ws / "characters.json"
            self.assertTrue(ep_path.is_file())
            self.assertTrue(chars_path.is_file())

            ep = json.loads(ep_path.read_text(encoding="utf-8"))
            self.assertEqual(ep["genre"], "romance")
            self.assertTrue(ep["anti_ai_craft"])

            job_on = root / "job_on"
            prepared_on = factory.prepare_job(ep_path, job_on, characters_path=chars_path)
            prompt_on = (job_on / prepared_on["cuts"][0]["prompt_file"]).read_text(encoding="utf-8")
            self.assertIn(ANTI_AI_CRAFT_BASELINE.splitlines()[0], prompt_on)
            self.assertIn(GENRE_PRESETS["romance"]["anti_ai_style_prompt"], prompt_on)

            ep_off = dict(ep, anti_ai_craft=False)
            ep_off_path = root / "episode_off.json"
            ep_off_path.write_text(json.dumps(ep_off, ensure_ascii=False), encoding="utf-8")
            job_off = root / "job_off"
            prepared_off = factory.prepare_job(ep_off_path, job_off, characters_path=chars_path)
            prompt_off = (job_off / prepared_off["cuts"][0]["prompt_file"]).read_text(encoding="utf-8")
            self.assertNotIn(ANTI_AI_CRAFT_BASELINE.splitlines()[0], prompt_off)

    def test_all_pinned_showcase_images_exist_match_hash_and_fit_budget(self):
        self.assertGreaterEqual(len(public_release.SHOWCASE_IMAGES), 7)
        for rel, expected_sha in public_release.SHOWCASE_IMAGES.items():
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing showcase image: {rel}")
            data = path.read_bytes()
            self.assertLessEqual(len(data), public_release.MAX_FILE_BYTES, f"Showcase too large: {rel}")
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected_sha, f"SHA mismatch: {rel}")
