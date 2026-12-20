# SPDX-License-Identifier: MIT
"""Apply semantic layout JSON to existing artwork; no network/model calls.

python tools/apply_layout_policy.py INPUT.json --output-dir OUTPUT [--font FONT.otf]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image

from src.layout_composer import compose_panel, geometric_qa, rebase_lettering
from src.layout_lettering import allocate_bands, place_bands
from src.layout_policy import compile_layout
from src.webtoon_stitcher import stitch_episode


def save(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_viewport_previews(output, plan):
    """Render reading stops without marking their visual quality as passed."""
    output = Path(output)
    qa = output / "viewport_qa"
    if qa.exists():
        raise FileExistsError("Preserve previous viewport evidence")
    qa.mkdir()
    cfg = plan["profile"]
    width = cfg["viewport_width"]
    height = cfg["viewport_height"]
    with Image.open(output / "full_strip.png") as raw:
        master = raw.convert("RGB")
        ratio = width / master.width
        mobile = master.resize((width, round(master.height * ratio)), Image.Resampling.LANCZOS)
    samples = []
    for index, decision in enumerate(plan["panels"]):
        start = max(0, min(max(0, mobile.height - height), round((decision["y"] + decision["height"] / 2) * ratio - height / 2)))
        name = f"viewport_{index + 1:03d}.png"
        crop_height = min(height, mobile.height - start)
        mobile.crop((0, start, width, start + crop_height)).save(qa / name)
        samples.append(
            {
                "path": "viewport_qa/" + name,
                "panel_id": decision["id"],
                "mobile_start_y": start,
                "width": width,
                "height": crop_height,
                "visual_review": "not_reviewed",
            }
        )
    save(
        output / "viewport_samples.json",
        {
            "source": "full_strip.png",
            "samples": samples,
            "scope": "rendered stops only; no eye tracking or aesthetic pass",
        },
    )
    return samples


def run(source, output, font=None):
    source = Path(source).resolve()
    output = Path(output).resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError("Output must stay in this project")
    if output.exists():
        raise FileExistsError("Preserve prior outputs; choose a fresh destination")
    data = json.loads(source.read_text(encoding="utf-8"))
    if not data.get("expected_ids"):
        raise ValueError("expected_ids is required to prevent silent manuscript loss")
    if any(panel.get("lettering_mode") not in {None, "measured_bands"} for panel in data["panels"]):
        raise ValueError("Unknown lettering_mode")
    width = data.get("profile", {}).get("canvas_width", 800)
    data["panels"] = [
        allocate_bands(panel, font, width) if panel.get("lettering_mode") == "measured_bands" else panel
        for panel in data["panels"]
    ]
    plan = compile_layout(data["panels"], data.get("profile"), expected_ids=data["expected_ids"])
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="layout-", dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        art = stage / "art"
        art.mkdir()
        cuts = []
        provenance = []
        for panel, decision in zip(data["panels"], plan["panels"]):
            image = (source.parent / panel["source_image"]).resolve()
            with Image.open(image) as opened:
                if opened.size != (panel["source_width"], panel["source_height"]):
                    raise ValueError(panel["id"] + ": source dimensions changed")
            decision["rule_color"] = plan["profile"]["rule_color"]
            rendered = compose_panel(
                image,
                decision,
                clue_marks=panel.get("clue_marks"),
                source_crop=panel.get("art_crop"),
            )
            name = panel["id"] + ".png"
            rendered.save(art / name)
            if panel.get("lettering_mode") == "measured_bands":
                words = place_bands(panel, decision, plan["profile"]["canvas_width"])
            else:
                words = rebase_lettering(
                    panel.get("dialogue", []),
                    panel["old_geometry"],
                    decision,
                    panel["old_geometry"]["canvas_height"],
                    decision["height"],
                    plan["profile"]["canvas_width"],
                    panel.get("source_canvas_width", 800),
                )
            cut = {
                "id": panel["id"],
                "page": len(cuts) // 4 + 1,
                "image": "art/" + name,
                "description": panel.get("description", ""),
                "prompt": "Existing artwork source; semantic layout derivative, not a new model call",
                "dialogue": words,
                "gap_after": decision["gap_after"],
                "reference_ids": panel.get("reference_ids", []),
                "characters": [],
            }
            if decision["gap_gradient_after"] is not None:
                cut["gap_gradient_after"] = decision["gap_gradient_after"]
            cuts.append(cut)
            provenance.append(
                {
                    "id": panel["id"],
                    "source": str(image),
                    "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
                    "annotations": panel,
                    "decision": decision,
                }
            )
        episode = {"title": data.get("title", "Layout candidate"), "cuts": cuts}
        qa = geometric_qa(episode, plan)
        if qa["issues"]:
            raise ValueError("Layout needs review: " + "; ".join(qa["issues"]))
        save(stage / "episode.json", episode)
        save(stage / "layout_plan.json", plan)
        save(stage / "geometry_qa.json", qa)
        save(stage / "layout_provenance.json", provenance)
        save(
            stage / "input_contract.json",
            {
                "source": str(source),
                "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "profile_source": "inline_profile" if "profile" in data else "DEFAULT_PROFILE snapshot",
                "profile": plan["profile"],
            },
        )
        stitch_episode(
            stage / "episode.json",
            stage,
            width=plan["profile"]["canvas_width"],
            font_path=font,
            top_padding=0,
            bottom_padding=0,
            max_height=data.get("max_part_height", 4000),
        )
        write_viewport_previews(stage, plan)
        # Atomic new directory publication; both paths are verified inside workspace.
        if not stage.resolve().is_relative_to(ROOT):
            raise ValueError("Unexpected staging root")
        os.replace(stage, output)
    return {"output": str(output), "panels": len(cuts), "height": plan["height"], "qa": qa}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--font", type=Path, default=None, help="Approved open font path (defaults to Pretendard Medium)")
    args = parser.parse_args(argv)
    try:
        result = run(args.input, args.output_dir, args.font)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"apply_layout_policy failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
