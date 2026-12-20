# SPDX-License-Identifier: MIT
"""Editorial B/C balloon sizing and semantic layout scaffolding helpers.

Purely local, deterministic geometry helpers built on top of Pretendard font
metrics (`balloon_sizing`, `font_policy`, `layout_policy`, `layout_composer`).
Never runs image models, edits bound hashes, or grants visual approval.
"""
from __future__ import annotations

import copy
import math
from pathlib import Path

from PIL import Image, ImageDraw

from .balloon_sizing import measure_balloon
from .bubble_renderer import _load_font
from .editorial_lettering import SCALE
from .factory import _load, _owned, _read, _save, job_status
from .font_policy import entry_font
from .layout_composer import rebase_lettering
from .layout_policy import compile_layout

_BALLOON_KINDS = frozenset({"normal", "thought", "shout"})
_SUPPORTED_KINDS = _BALLOON_KINDS | {"narration", "sfx"}
_DEFAULT_FONT_SIZES = {
    "normal": 32,
    "thought": 30,
    "shout": 34,
    "narration": 28,
    "sfx": 46,
}


def _reject_linked(path: Path) -> Path:
    for candidate in (path, *path.parents):
        if candidate.is_symlink() or (hasattr(candidate, "is_junction") and candidate.is_junction()):
            raise ValueError(f"Refusing linked path: {candidate}")
    return path.resolve()


def _ceil4(value: float) -> int:
    return max(4, math.ceil(value / 4) * 4)


def _measure_narration(text: str, *, font_path: Path, font_size: int, canvas_width: int) -> tuple[int, int, float]:
    lines = text.split("\n")
    if any(not line.strip() for line in lines):
        raise ValueError("Supply nonempty authored lines; split blank paragraphs separately")
    font = _load_font(font_path, font_size * SCALE, text)
    bounds = [font.getbbox(line) for line in lines]
    widths = [(b[2] - b[0]) / SCALE for b in bounds]
    heights = [(b[3] - b[1]) / SCALE for b in bounds]
    line_gap = font_size * 0.23
    block_h = sum(heights) + line_gap * (len(lines) - 1)
    width = _ceil4(max(widths) + 48)
    height = _ceil4(block_h + 36)
    if width > canvas_width - 24:
        raise ValueError("Narration box exceeds canvas width; add line breaks without shrinking text")
    return width, height, line_gap


def _measure_sfx(
    text: str,
    *,
    font_path: Path,
    font_size: int,
    canvas_width: int,
    angle: float = 0,
    tracking: float = 0,
    halo: float = 1.0,
) -> tuple[int, int, float]:
    if "\n" in text:
        raise ValueError("editorial sfx must be a single line")
    if isinstance(angle, bool) or not isinstance(angle, (int, float)) or not math.isfinite(angle) or abs(angle) > 45:
        raise ValueError("sfx angle must be finite and within 45 degrees")
    if isinstance(tracking, bool) or not isinstance(tracking, (int, float)) or not math.isfinite(tracking):
        raise ValueError("sfx tracking must be finite")
    if isinstance(halo, bool) or not isinstance(halo, (int, float)) or not math.isfinite(halo) or not 0 <= halo <= 20:
        raise ValueError("sfx halo must be finite and between 0 and 20")
    font = _load_font(font_path, font_size * SCALE, text)
    scaled_tracking = tracking * SCALE
    advance = max(1.0, sum(font.getlength(c) for c in text) + scaled_tracking * (len(text) - 1))
    stroke = max(0, round(halo * SCALE))
    pad = round((font_size * 0.35 + 5) * SCALE)
    tile = Image.new("RGBA", (math.ceil(advance + pad * 2), font_size * SCALE * 2 + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    x = pad
    for char in text:
        draw.text((x, pad), char, font=font, fill="#242126", stroke_width=stroke, stroke_fill="white", anchor="lt")
        x += font.getlength(char) + scaled_tracking
    bbox = tile.getbbox()
    if bbox is None:
        raise ValueError("SFX rendered no visible pixels")
    tile = tile.crop(bbox).rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    width = _ceil4(tile.width / SCALE + 16)
    height = _ceil4(tile.height / SCALE + 16)
    if width > canvas_width - 16:
        raise ValueError("SFX exceeds canvas width; reduce font size or angle")
    return width, height, 0.0


def measure_dialogue_entry(
    text: str,
    *,
    kind: str = "normal",
    variant: str = "B",
    font_size: int | None = None,
    weight: str | None = None,
    font_path=None,
    canvas_width: int = 800,
    panel_height: int | None = None,
    angle: float = 0,
    tracking: float = 0,
    halo: float = 1.0,
) -> dict[str, object]:
    """Measure exact pixel and optional normalized dimensions for any editorial lettering entry."""
    if kind not in _SUPPORTED_KINDS:
        raise ValueError(f"Unsupported dialogue type: {kind!r}")
    if isinstance(canvas_width, bool) or not isinstance(canvas_width, int) or canvas_width < 64:
        raise ValueError("canvas_width must be an integer >= 64")
    if panel_height is not None and (isinstance(panel_height, bool) or not isinstance(panel_height, int) or panel_height < 1):
        raise ValueError("panel_height must be a positive integer")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a nonempty string")

    resolved_size = font_size if font_size is not None else _DEFAULT_FONT_SIZES[kind]
    if isinstance(resolved_size, bool) or not isinstance(resolved_size, int) or not 1 <= resolved_size <= 512:
        raise ValueError("font_size must be an integer from 1 to 512")
    resolved_weight = weight if weight is not None else ("bold" if kind in {"shout", "sfx"} else "regular")
    normalized_text = text.replace("\r\n", "\n").replace("\r", "\n")
    chosen = entry_font({"weight": resolved_weight}, font_path)

    if kind in _BALLOON_KINDS:
        measured = measure_balloon(
            normalized_text,
            font_path=chosen,
            font_size=resolved_size,
            variant=variant,
            max_width=canvas_width - 24,
        )
        width, height, line_gap = measured.width, measured.height, measured.line_gap
        used_variant: str | None = variant
    elif kind == "narration":
        width, height, line_gap = _measure_narration(
            normalized_text, font_path=chosen, font_size=resolved_size, canvas_width=canvas_width
        )
        used_variant = None
    else:
        width, height, line_gap = _measure_sfx(
            normalized_text,
            font_path=chosen,
            font_size=resolved_size,
            canvas_width=canvas_width,
            angle=angle,
            tracking=tracking,
            halo=halo,
        )
        used_variant = None

    return {
        "type": kind,
        "variant": used_variant,
        "font_size": resolved_size,
        "weight": resolved_weight,
        "width": width,
        "height": height,
        "line_gap": round(line_gap, 3),
        "normalized_size": [width / canvas_width, height / panel_height] if panel_height else None,
    }


def _wrap_for_canvas(
    text: str,
    *,
    kind: str,
    variant: str,
    font_size: int,
    weight: str,
    font_path,
    canvas_width: int,
) -> str:
    """Wrap overly wide single-line text at spaces without shrinking type or altering words."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if "\n" in normalized or kind == "sfx":
        return normalized
    try:
        measure_dialogue_entry(
            normalized,
            kind=kind,
            variant=variant,
            font_size=font_size,
            weight=weight,
            font_path=font_path,
            canvas_width=canvas_width - 40,
        )
        return normalized
    except ValueError:
        pass
    words = normalized.split(" ")
    if len(words) < 2:
        return normalized
    mid = len(normalized) / 2
    best_split = min(range(1, len(words)), key=lambda idx: abs(len(" ".join(words[:idx])) - mid))
    candidate = " ".join(words[:best_split]) + "\n" + " ".join(words[best_split:])
    try:
        measure_dialogue_entry(
            candidate,
            kind=kind,
            variant=variant,
            font_size=font_size,
            weight=weight,
            font_path=font_path,
            canvas_width=canvas_width,
        )
        return candidate
    except ValueError:
        return normalized


def _starter_anchor(index: int, total: int, position: str, bw: int, bh: int, canvas_width: int, scaled_h: int) -> list[float]:
    margin_x = 16
    margin_y = 12
    usable_w = max(1, canvas_width - bw - margin_x * 2)
    usable_h = max(1, scaled_h - bh - margin_y * 2)
    if "right" in position:
        x = canvas_width - bw - margin_x
    elif "left" in position:
        x = margin_x
    elif total > 1:
        frac = index / max(1, total - 1)
        x = margin_x + round(usable_w * frac)
    else:
        x = (canvas_width - bw) // 2
    if "bottom" in position:
        y = scaled_h - bh - margin_y
    elif position == "center":
        y = (scaled_h - bh) // 2
    else:
        # Stagger vertical starter anchors to prevent overlapping before visual placement.
        y = margin_y + index * min(max(48, bh + 12), max(48, usable_h // max(1, total)))
    x = max(12, min(canvas_width - bw - 12, x))
    y = max(4, min(max(4, scaled_h - bh - 4), y))
    return [round(x / canvas_width, 4), round(y / scaled_h, 4)]


def scaffold_layout_from_job(
    job_dir: str | Path,
    output_path: str | Path,
    *,
    canvas_width: int = 800,
    font_size: int = 32,
    default_variant: str = "B",
    font_path=None,
) -> dict[str, object]:
    """Generate a measured editorial layout JSON scaffold from a prepared/imported job."""
    if default_variant not in ("B", "C"):
        raise ValueError("default_variant must be B or C")
    if isinstance(canvas_width, bool) or not isinstance(canvas_width, int) or not 320 <= canvas_width <= 4096:
        raise ValueError("canvas_width must be an integer between 320 and 4096")
    if isinstance(font_size, bool) or not isinstance(font_size, int) or not 16 <= font_size <= 128:
        raise ValueError("font_size must be an integer between 16 and 128")

    root, job = _load(job_dir)
    status = job_status(root)
    if status["missing"] or status["changed"]:
        raise ValueError("All raw cuts must be imported and intact before layout-plan: " + ", ".join(status["missing"] + status["changed"]))

    target = _reject_linked(Path(output_path))
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing layout file: {target}")

    episode = _read(_owned(root, job["episode"]))
    cuts = episode["cuts"]
    expected_ids = [cut["id"] for cut in job["cuts"]]
    if [cut["id"] for cut in cuts] != expected_ids:
        raise ValueError("Current manuscript cut order differs from job.json")

    panels = []
    missing_protected = []
    total = len(cuts)
    for idx, (cut, record) in enumerate(zip(cuts, job["cuts"])):
        raw_path = _owned(root, record["imported"]["image"])
        with Image.open(raw_path) as image:
            src_w, src_h = image.size
        scaled_h = max(1, round(src_h * canvas_width / src_w))
        if idx == 0:
            role, link_after = "establish", ("ending" if total == 1 else "beat")
        elif idx == total - 1:
            role, link_after = "reveal", "ending"
        else:
            role, link_after = "action", "beat"

        dialogue_entries = []
        raw_dialogue = cut.get("dialogue", [])
        for d_idx, entry in enumerate(raw_dialogue):
            kind = entry.get("type", "normal")
            size = font_size if kind in _BALLOON_KINDS else _DEFAULT_FONT_SIZES[kind]
            weight = "bold" if kind in {"shout", "sfx"} else "regular"
            text = _wrap_for_canvas(
                entry["text"],
                kind=kind,
                variant=default_variant,
                font_size=size,
                weight=weight,
                font_path=font_path,
                canvas_width=canvas_width,
            )
            measured = measure_dialogue_entry(
                text,
                kind=kind,
                variant=default_variant,
                font_size=size,
                weight=weight,
                font_path=font_path,
                canvas_width=canvas_width,
                panel_height=scaled_h,
            )
            bw, bh = int(measured["width"]), int(measured["height"])
            anchor = _starter_anchor(
                d_idx,
                len(raw_dialogue),
                entry.get("position", "auto"),
                bw,
                bh,
                canvas_width,
                scaled_h,
            )
            item: dict[str, object] = {
                "speaker": entry.get("speaker", ""),
                "text": text,
                "type": kind,
                "style": "editorial",
                "font_size": size,
                "weight": weight,
                "box": [anchor[0], anchor[1], bw / canvas_width, bh / scaled_h],
                "art_anchor": anchor,
                "protected_art_boxes": [],
            }
            if kind in _BALLOON_KINDS:
                item["balloon_variant"] = default_variant
            elif kind == "sfx":
                item["angle"] = 0
                item["halo"] = 2.0
            dialogue_entries.append(item)

        if dialogue_entries:
            missing_protected.append(cut["id"])

        panels.append({
            "id": cut["id"],
            "role": role,
            "time_layer": "present",
            "link_after": link_after,
            "alignment": "center",
            "emphasis": "none",
            "source_image": str(raw_path),
            "source_width": src_w,
            "source_height": src_h,
            "source_canvas_width": canvas_width,
            "old_geometry": {
                "x": 0,
                "top": 0,
                "art_width": canvas_width,
                "art_height": scaled_h,
                "canvas_height": scaled_h,
            },
            "description": cut.get("description", ""),
            "dialogue": dialogue_entries,
        })

    layout = {
        "title": episode["title"],
        "expected_ids": expected_ids,
        "profile": {"canvas_width": canvas_width},
        "panels": panels,
    }
    _save(target, layout)
    return {
        "status": "scaffolded",
        "layout_file": str(target),
        "panel_count": len(panels),
        "visual_review": "not_reviewed",
        "panels_missing_protected_boxes": missing_protected,
        "next_steps": [
            "1. Inspect every raw PNG and refine role, link_after, art_anchor, protected_art_boxes, tail, and balloon_variant.",
            f'2. Run: python -m src layout-plan "{root}" --update "{target}"',
            f'3. Run: python -m src build-layout "{root}" "{target}" --output-dir <NEW_OUTPUT_DIR>',
        ],
    }


def sync_layout_file(job_dir: str | Path, layout_path: str | Path, *, font_path=None) -> dict[str, object]:
    """Refresh raw image metadata & exact measured B/C boxes while preserving authored decisions."""
    root, job = _load(job_dir)
    status = job_status(root)
    if status["missing"] or status["changed"]:
        raise ValueError("All raw cuts must be imported and intact before layout-plan --update")

    target = _reject_linked(Path(layout_path))
    if not target.is_file():
        raise FileNotFoundError(f"Layout file not found: {target}")
    data = _read(target)
    expected_ids = [cut["id"] for cut in job["cuts"]]
    if data.get("expected_ids") != expected_ids or [p.get("id") for p in data.get("panels", [])] != expected_ids:
        raise ValueError("Layout must preserve all current scene IDs and order")

    canvas_width = data.get("profile", {}).get("canvas_width", 800)
    updated = copy.deepcopy(data)
    updated_panels = []
    missing_protected = []
    for panel, record in zip(updated["panels"], job["cuts"]):
        raw_path = _owned(root, record["imported"]["image"])
        with Image.open(raw_path) as image:
            src_w, src_h = image.size
        scaled_h = max(1, round(src_h * canvas_width / src_w))
        header = panel.get("header_height", 0)
        footer = panel.get("footer_height", 0)
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (header, footer)):
            raise ValueError(f"{panel.get('id', 'panel')}: header_height/footer_height must be nonnegative integers")
        old_canvas_h = header + scaled_h + footer
        panel["source_image"] = str(raw_path)
        panel["source_width"] = src_w
        panel["source_height"] = src_h
        panel["source_canvas_width"] = canvas_width
        panel["old_geometry"] = {
            "x": 0,
            "top": header,
            "art_width": canvas_width,
            "art_height": scaled_h,
            "canvas_height": old_canvas_h,
        }
        has_missing_protected = False
        for entry in panel.get("dialogue", []):
            if entry.get("style") != "editorial":
                continue
            if not entry.get("protected_art_boxes"):
                has_missing_protected = True
            kind = entry.get("type", "normal")
            variant = entry.get("balloon_variant", "B")
            size = entry.get("font_size", _DEFAULT_FONT_SIZES[kind])
            weight = entry.get("weight", "bold" if kind in {"shout", "sfx"} else "regular")
            measured = measure_dialogue_entry(
                entry["text"],
                kind=kind,
                variant=variant,
                font_size=size,
                weight=weight,
                font_path=font_path,
                canvas_width=canvas_width,
                panel_height=old_canvas_h,
                angle=entry.get("angle", 0),
                tracking=entry.get("tracking", 0),
                halo=entry.get("halo", 1.0),
            )
            bw, bh = int(measured["width"]), int(measured["height"])
            old_box = entry.get("box", [0.05, 0.05, bw / canvas_width, bh / old_canvas_h])
            bx, by = float(old_box[0]), float(old_box[1])
            if entry.get("art_anchor") is None:
                bx = max(0.0, min((canvas_width - bw) / canvas_width, bx))
                by = max(0.0, min(max(0.0, (old_canvas_h - bh) / old_canvas_h), by))
            entry["box"] = [bx, by, bw / canvas_width, bh / old_canvas_h]
        if has_missing_protected:
            missing_protected.append(panel["id"])
        updated_panels.append(panel)

    plan = compile_layout(updated_panels, updated.get("profile"), expected_ids=expected_ids)
    issues = []
    for panel, decision in zip(updated_panels, plan["panels"]):
        try:
            rebase_lettering(
                panel.get("dialogue", []),
                panel["old_geometry"],
                decision,
                panel["old_geometry"]["canvas_height"],
                decision["height"],
                canvas_width,
                canvas_width,
            )
        except ValueError as error:
            issues.append(f"{panel['id']}: {error}")
    if issues:
        raise ValueError("Layout geometry check failed (fix art_anchor / protected_art_boxes / line breaks): " + "; ".join(issues))

    _save(target, updated)
    return {
        "status": "updated",
        "layout_file": str(target),
        "panel_count": len(updated_panels),
        "canvas_width": canvas_width,
        "height": plan["height"],
        "panels_missing_protected_boxes": missing_protected,
        "visual_review": "not_reviewed",
    }
