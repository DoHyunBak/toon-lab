# SPDX-License-Identifier: MIT
"""Authored, supersampled balloon contours and expressive type overlays.

This draws lettering, not scene artwork. Body boxes are measured independently
of tails; text never shrinks or clips to silently fit an unsuitable balloon.
"""
from __future__ import annotations

import math
import unicodedata

from PIL import Image, ImageDraw

from .bubble_renderer import BubbleLayoutError, _explicit_box, _load_font, _normalized
from .font_policy import entry_font

SCALE = 4


def _finite_number(value, label: str, *, lo: float | None = None, hi: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise BubbleLayoutError(f"{label} must be a finite number")
    if lo is not None and value < lo:
        raise BubbleLayoutError(f"{label} must be >= {lo}")
    if hi is not None and value > hi:
        raise BubbleLayoutError(f"{label} must be <= {hi}")
    return float(value)


def _curve(a, b, c, d, steps=30):
    return [
        (
            (1 - t) ** 3 * a[0] + 3 * (1 - t) ** 2 * t * b[0] + 3 * (1 - t) * t * t * c[0] + t ** 3 * d[0],
            (1 - t) ** 3 * a[1] + 3 * (1 - t) ** 2 * t * b[1] + 3 * (1 - t) * t * t * c[1] + t ** 3 * d[1],
        )
        for t in (i / steps for i in range(1, steps + 1))
    ]


def _ring(body, angle, kind):
    x0, y0, x1, y1 = body
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    rx = (x1 - x0) / 2
    ry = (y1 - y0) / 2
    co, si = math.cos(angle), math.sin(angle)
    # Soft squircle with small asymmetry: more useful text area than an ellipse,
    # without the round-rectangle/button appearance of UI labels.
    n = 2 if kind == "measured" else (2.25 if kind != "shout" else 2.05)
    gain = 1 if kind == "measured" else 1 + 0.012 * math.sin(3 * angle + 0.6)
    if kind == "shout":
        gain += 0.045 * math.cos(11 * angle) + 0.018 * math.sin(7 * angle)
    return (
        cx + rx * math.copysign(abs(co) ** (2 / n), co) * gain,
        cy + ry * math.copysign(abs(si) ** (2 / n), si) * gain,
    )


def _outline(body, kind, tip, measured=False):
    x0, y0, x1, y1 = body
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    rx = (x1 - x0) / 2
    ry = (y1 - y0) / 2
    if kind == "narration":
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    contour = "measured" if measured and kind != "shout" else kind
    if tip is None or kind in {"thought", "narration"}:
        return [_ring(body, 2 * math.pi * i / 180, contour) for i in range(180)]
    angle = math.atan2((tip[1] - cy) / ry, (tip[0] - cx) / rx)
    if ((tip[0] - cx) / rx) ** 2 + ((tip[1] - cy) / ry) ** 2 <= 1:
        raise BubbleLayoutError("editorial tail must end outside the balloon body")
    # Narrow attachment and restrained curvature keep the tail slender.
    delta = 0.045
    points = [_ring(body, angle + delta + (2 * math.pi - 2 * delta) * i / 160, contour) for i in range(161)]
    a = points[-1]
    b = points[0]
    length = math.dist(tip, _ring(body, angle, contour))
    if length > 180:
        raise BubbleLayoutError("editorial tail is too long; place body closer to speaker")
    vx, vy = tip[0] - (a[0] + b[0]) / 2, tip[1] - (a[1] + b[1]) / 2
    length0 = max(1, math.hypot(vx, vy))
    nx, ny = -vy / length0, vx / length0
    points += _curve(
        a,
        (a[0] + vx * 0.35 + nx * 2.5, a[1] + vy * 0.35 + ny * 2.5),
        (tip[0] - vx * 0.18 + nx * 0.6, tip[1] - vy * 0.18 + ny * 0.6),
        tip,
    )
    points += _curve(
        tip,
        (tip[0] - vx * 0.20 - nx * 0.6, tip[1] - vy * 0.20 - ny * 0.6),
        (b[0] + vx * 0.32 - nx * 1.8, b[1] + vy * 0.32 - ny * 1.8),
        b,
    )
    return points


def render_editorial(image, entries, *, font_path, font_size, min_font_size):
    w, h = image.size
    ss = SCALE
    overlay = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    occupied = []
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("style") != "editorial":
            raise BubbleLayoutError("Do not mix editorial and legacy lettering in one image")
        text = entry.get("text")
        kind = entry.get("type", "normal")
        size = entry.get("font_size", font_size)
        if not isinstance(text, str) or not text.strip():
            raise BubbleLayoutError("text must be nonempty")
        if any(unicodedata.category(c) == "Cc" and c not in "\n\r" for c in text):
            raise BubbleLayoutError("text contains unsupported control characters")
        if kind not in {"normal", "thought", "shout", "narration", "sfx"}:
            raise BubbleLayoutError("unknown editorial type")
        if type(size) is not int or not min_font_size <= size <= 512:
            raise BubbleLayoutError("invalid editorial font_size")
        body = _explicit_box(entry["box"], w, h)
        chosen = entry_font(entry, font_path)
        font = _load_font(chosen, size * ss, text)
        measured = None
        if "balloon_variant" in entry:
            if kind in {"narration", "sfx"}:
                raise BubbleLayoutError("B/C sizing applies only to balloons")
            from .balloon_sizing import measure_balloon

            measured = measure_balloon(text, font_path=chosen, font_size=size, variant=entry["balloon_variant"])
            if (body[2] - body[0], body[3] - body[1]) != (measured.width, measured.height):
                _, _, w_norm, h_norm = _normalized(entry["box"], 4, "box")
                bw, bh = body[2] - body[0], body[3] - body[1]
                if (
                    round(w_norm * w) == measured.width
                    and round(h_norm * h) == measured.height
                    and abs(bw - measured.width) <= 1
                    and abs(bh - measured.height) <= 1
                    and body[0] + measured.width <= w
                    and body[1] + measured.height <= h
                ):
                    body = (body[0], body[1], body[0] + measured.width, body[1] + measured.height)
                else:
                    raise BubbleLayoutError("Authored body differs from B/C measured dimensions")
        ink = entry.get("ink", "#242126")
        if kind == "sfx":
            if "\n" in text:
                raise BubbleLayoutError("editorial sfx must be a single line")
            angle = entry.get("angle", 0)
            if isinstance(angle, bool) or not isinstance(angle, (int, float)) or not math.isfinite(angle) or abs(angle) > 45:
                raise BubbleLayoutError("sfx angle must be finite and within 45 degrees")
            tracking = _finite_number(entry.get("tracking", 0), "sfx tracking", lo=-size * 0.5, hi=size * 4) * ss
            halo = _finite_number(entry.get("halo", 1.0), "sfx halo", lo=0, hi=20)
            advance = max(1.0, sum(font.getlength(c) for c in text) + tracking * (len(text) - 1))
            stroke = max(0, round(halo * ss))
            pad = round((size * 0.35 + 5) * ss)
            tile = Image.new("RGBA", (math.ceil(advance + pad * 2), size * ss * 2 + pad * 2), (0, 0, 0, 0))
            tile_draw = ImageDraw.Draw(tile)
            x = pad
            for char in text:
                tile_draw.text(
                    (x, pad),
                    char,
                    font=font,
                    fill=ink,
                    stroke_width=stroke,
                    stroke_fill=entry.get("halo_ink", "white"),
                    anchor="lt",
                )
                x += font.getlength(char) + tracking
            bbox = tile.getbbox()
            if bbox is None:
                raise BubbleLayoutError("SFX rendered no visible pixels")
            tile = tile.crop(bbox).rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
            if tile.width > (body[2] - body[0]) * ss or tile.height > (body[3] - body[1]) * ss:
                raise BubbleLayoutError("SFX does not fit authored area; enlarge box or change font size")
            x = round(((body[0] + body[2]) * ss - tile.width) / 2)
            y = round(((body[1] + body[3]) * ss - tile.height) / 2)
            overlay.alpha_composite(tile, (x, y))
            foot = (x / ss, y / ss, (x + tile.width) / ss, (y + tile.height) / ss)
        else:
            tip = None
            if entry.get("tail") is not None:
                tx, ty = _normalized(entry["tail"], 2, "tail")
                tip = (tx * w, ty * h)
            points = _outline(body, kind, tip, measured=measured is not None)
            foot = (
                min(px for px, _ in points),
                min(py for _, py in points),
                max(px for px, _ in points),
                max(py for _, py in points),
            )
            line_width = _finite_number(entry.get("line_width", 1.5), "line_width", lo=0.25, hi=20)
            line = max(1, round(line_width * ss))
            if tip and kind == "thought":
                cx = (body[0] + body[2]) / 2
                cy = (body[1] + body[3]) / 2
                angle = math.atan2((tip[1] - cy) / ((body[3] - body[1]) / 2), (tip[0] - cx) / ((body[2] - body[0]) / 2))
                start = _ring(body, angle, "measured" if measured else kind)
                for t, radius in ((0.30, 8.0), (0.60, 5.8), (0.88, 3.8)):
                    x = start[0] + (tip[0] - start[0]) * t
                    y = start[1] + (tip[1] - start[1]) * t
                    draw.ellipse(
                        ((x - radius) * ss, (y - radius) * ss, (x + radius) * ss, (y + radius) * ss),
                        fill="#fffefa",
                        outline="#222222",
                        width=max(line, round(2.2 * ss)),
                    )
                    foot = (
                        min(foot[0], x - radius),
                        min(foot[1], y - radius),
                        max(foot[2], x + radius),
                        max(foot[3], y + radius),
                    )
            scaled_points = [(round(px * ss), round(py * ss)) for px, py in points]
            draw.polygon(scaled_points, fill="#fffefa")
            draw.line(scaled_points + [scaled_points[0]], fill="#222222", width=line, joint="curve")
            lines = text.split("\n")
            spacing = measured.line_gap * ss if measured else round(size * 0.23 * ss)
            boxes = [font.getbbox(line_text) for line_text in lines]
            widths = [b[2] - b[0] for b in boxes]
            heights = [b[3] - b[1] for b in boxes]
            total = sum(heights) + spacing * (len(lines) - 1)
            if max(widths) > (body[2] - body[0] - 32) * ss or total > (body[3] - body[1] - 28) * ss:
                raise BubbleLayoutError("Text exceeds editorial body padding; change the authored body, not the text")
            y = ((body[1] + body[3]) * ss - total) / 2 - ss
            if measured:
                y = (body[1] + measured.text_boxes[0][1]) * ss
            for text_line, bbox, tw, th in zip(lines, boxes, widths, heights):
                x = ((body[0] + body[2]) * ss - tw) / 2 - bbox[0]
                draw.text((round(x), round(y - bbox[1])), text_line, font=font, fill=ink)
                y += th + spacing
        if foot[0] < 0 or foot[1] < 0 or foot[2] > w or foot[3] > h:
            raise BubbleLayoutError("editorial lettering exceeds canvas")
        if any(
            not (foot[2] + 3 <= other[0] or other[2] + 3 <= foot[0] or foot[3] + 3 <= other[1] or other[3] + 3 <= foot[1])
            for other in occupied
        ):
            raise BubbleLayoutError("editorial lettering footprints overlap")
        occupied.append(foot)
    mode = "RGBA" if image.mode in {"RGBA", "LA", "PA"} or "transparency" in image.info else "RGB"
    return Image.alpha_composite(
        image.convert("RGBA"),
        overlay.resize(image.size, Image.Resampling.LANCZOS),
    ).convert(mode)
