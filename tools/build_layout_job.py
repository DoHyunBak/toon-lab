# SPDX-License-Identifier: MIT
"""Bind an existing factory job to semantic assembly and a fresh visual review.

python tools/build_layout_job.py JOB INPUT.json --output-dir NEW [--font FONT]
Only current imported raw files, current dialogue and exact scene order may be
assembled. This does not submit visual QA or grant human/publication approval.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.factory import _load, _owned, _read, _reset_review, _save, _sha, job_status
from src.generation_policy import validate_generation_job
from src.workflow_policy import workflow_status
from tools.apply_layout_policy import run


_EDITORIAL_LAYOUT_KEYS = frozenset({
    "style",
    "box",
    "tail",
    "font_size",
    "balloon_variant",
    "art_anchor",
    "protected_art_boxes",
    "body_placement",
    "weight",
    "font",
    "ink",
    "line_width",
    "angle",
    "tracking",
    "halo",
    "halo_ink",
    "position",
})


def _text_matches_manuscript(layout_text: str, manuscript_text: str) -> bool:
    if not isinstance(layout_text, str) or not isinstance(manuscript_text, str):
        return False
    if layout_text == manuscript_text:
        return True
    if re.sub(r"[ \t]*\r?\n[ \t]*", " ", layout_text.strip()) == re.sub(
        r"[ \t]*\r?\n[ \t]*", " ", manuscript_text.strip()
    ):
        return True
    return layout_text.replace("\r\n", "\n").replace("\n", "") == manuscript_text.replace(
        "\r\n", "\n"
    ).replace("\n", "")


def _dialogue_matches_manuscript(panel_dialogue, cut_dialogue) -> bool:
    if not isinstance(panel_dialogue, list) or not isinstance(cut_dialogue, list):
        return False
    if len(panel_dialogue) != len(cut_dialogue):
        return False
    for p, c in zip(panel_dialogue, cut_dialogue):
        if not isinstance(p, dict) or not isinstance(c, dict):
            return False
        if p.get("speaker", "") != c.get("speaker", ""):
            return False
        if p.get("type", "normal") != c.get("type", "normal"):
            return False
        if not _text_matches_manuscript(p.get("text", ""), c.get("text", "")):
            return False
        for key, value in c.items():
            if key in _EDITORIAL_LAYOUT_KEYS or key in {"text", "speaker", "type"}:
                continue
            if p.get(key) != value:
                return False
        if set(p) - set(c) - _EDITORIAL_LAYOUT_KEYS:
            return False
    return True


def build_layout_job(job_dir, layout_input, output_dir, font=None):
    root, job = _load(job_dir)
    validate_generation_job(root, job)
    if workflow_status(root, job)["status"] != "reviewed":
        raise ValueError("Adopt the current reviewed workflow first")
    status = job_status(root)
    if status["missing"] or status["changed"]:
        raise ValueError("All current raw imports must be intact before layout")

    episode_path = _owned(root, job["episode"])
    episode_digest = _sha(episode_path)
    episode = _read(episode_path)
    source = Path(layout_input).resolve()
    data = _read(source)
    expected = [cut["id"] for cut in job["cuts"]]
    if data.get("expected_ids") != expected or [panel["id"] for panel in data["panels"]] != expected:
        raise ValueError("Layout must preserve all current scene IDs and order")
    if [cut["id"] for cut in episode["cuts"]] != expected:
        raise ValueError("Current manuscript order changed")

    for panel, cut, record in zip(data["panels"], episode["cuts"], job["cuts"]):
        raw = _owned(root, record["imported"]["image"])
        if (source.parent / panel["source_image"]).resolve() != raw:
            raise ValueError("Layout source must be the current imported raw: " + cut["id"])
        if not _dialogue_matches_manuscript(panel.get("dialogue", []), cut.get("dialogue", [])) or panel.get("description", "") != cut.get("description", ""):
            raise ValueError("Layout dialogue/description differs from current manuscript: " + cut["id"])

    destination = Path(output_dir).resolve()
    if destination.exists():
        raise FileExistsError("Preserve previous assembly; choose a fresh directory")
    if not source.is_relative_to(ROOT) or not destination.is_relative_to(ROOT):
        raise ValueError("Keep assembly in this project")

    # Immutable per-build snapshot; generation inputs and old review stay intact.
    history = root / "layout_inputs"
    history.mkdir(exist_ok=True)
    version = 1
    while (history / f"v{version:03d}").exists():
        version += 1
    snapshot = history / f"v{version:03d}"
    snapshot.mkdir()
    for panel in data["panels"]:
        panel["source_image"] = str((source.parent / panel["source_image"]).resolve())
    frozen = snapshot / "input.json"
    _save(frozen, data)
    frozen_digest = _sha(frozen)
    _save(
        snapshot / "origin.json",
        {
            "path": str(source),
            "sha256": _sha(source),
            "source_episode_sha256": _sha(_owned(root, job["episode"])),
        },
    )

    run(frozen, destination, font)
    if _sha(episode_path) != episode_digest or _sha(frozen) != frozen_digest:
        raise ValueError("Assembly inputs changed during rendering; do not bind this output")
    if any(_sha(_owned(root, cut["imported"]["image"])) != cut["imported"]["sha256"] for cut in job["cuts"]):
        raise ValueError("Raw art changed during rendering; do not bind this output")

    manifest = destination / "manifest.json"
    job["output"] = {
        "manifest": str(manifest),
        "sha256": _sha(manifest),
        "episode_sha256": episode_digest,
        "approval": "not_reviewed",
        "assembly_input": {"path": frozen.relative_to(root).as_posix(), "sha256": _sha(frozen)},
        "assembly_files": [
            {"path": name, "sha256": _sha(destination / name)}
            for name in ("episode.json", "layout_plan.json", "layout_provenance.json", "input_contract.json")
        ],
        "assembly_mode": "semantic_layout_with_measured_lettering",
    }
    job["output_directory"] = str(destination)
    _reset_review(root, job)
    _save(root / "job.json", job)
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("job", type=Path)
    parser.add_argument("layout_input", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--font", type=Path)
    args = parser.parse_args(argv)
    try:
        manifest = build_layout_job(args.job, args.layout_input, args.output_dir, args.font)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"build_layout_job failed: {error}\n")
    print(json.dumps({"manifest": str(manifest), "visual_review": "not_reviewed"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
