# SPDX-License-Identifier: MIT
"""Deterministic semantic layout planning; no inferred story or automatic art score.

Editorial profile values are project defaults, not universal aesthetic laws.
See docs/public/EDITORIAL_LETTERING_PLAYBOOK.md for editing guidance.
"""
from __future__ import annotations

import copy
import math
import re

from PIL import ImageColor

ROLES = {
    "card",
    "establish",
    "wide",
    "action",
    "reaction",
    "emotion",
    "insert",
    "impact",
    "relationship",
    "reveal",
}
TRANSITION_KINDS = {
    "continuous",
    "beat",
    "scene_change",
    "memory_enter",
    "memory_exit",
    "ending",
}
DEFAULT_PROFILE = {
    "canvas_width": 800,
    "viewport_width": 390,
    "viewport_height": 844,
    "width_ratios": {
        "card": 1,
        "establish": 1,
        "wide": 1,
        "action": 0.95,
        "reaction": 0.86,
        "emotion": 0.86,
        "insert": 0.74,
        "impact": 0.82,
        "relationship": 0.96,
        "reveal": 1,
    },
    "max_art_viewport_ratios": None,
    "gap_viewport_ratios": {
        "continuous": 0.035,
        "beat": 0.065,
        "scene_change": 0.18,
        "memory_enter": 0.18,
        "memory_exit": 0.18,
        "ending": 0.10,
    },
    "present_paper": "#ffffff",
    "memory_paper": "#f7eee2",
    "rule_color": "#292724",
    "rule_width_ratio": 0.0025,
    "memory_edge_ratio": 0.035,
    "ending_edge_ratio": 0.05,
}


def _number(value, name, lo, hi):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not lo <= value <= hi
    ):
        raise ValueError(f"{name} out of range")
    return value


def _box(box, name):
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        raise ValueError(f"{name} needs [x,y,width,height]")
    x, y, w, h = [_number(v, name, 0, 1) for v in box]
    if w <= 0 or h <= 0 or x + w > 1 + 1e-9 or y + h > 1 + 1e-9:
        raise ValueError(f"{name} outside normalized bounds")
    return [x, y, w, h]


def compile_layout(panels, profile=None, *, expected_ids=None):
    """Keep order, derive widths/ends/transitions, and preserve every story identity.

    Requires editorial role/time/link annotations. It cannot derive them from images.
    Cards do not count as story scenes. Numeric choices never prove visual quality.
    """
    cfg = copy.deepcopy(DEFAULT_PROFILE)
    if profile:
        unknown = set(profile) - set(cfg)
        if unknown:
            raise ValueError("Unknown profile fields: " + ",".join(sorted(unknown)))
        for key, value in profile.items():
            cfg[key] = copy.deepcopy(value)

    width = cfg["canvas_width"]
    vw = cfg["viewport_width"]
    vh = cfg["viewport_height"]
    for name, value in [("canvas_width", width), ("viewport_width", vw), ("viewport_height", vh)]:
        if type(value) is not int or not 32 <= value <= 16000:
            raise ValueError(name + " must be a positive integer size")

    if set(cfg["width_ratios"]) != ROLES:
        raise ValueError("width_ratios must specify every known role")
    for key, value in cfg["width_ratios"].items():
        _number(value, key, 0.45, 1)

    limits = cfg["max_art_viewport_ratios"]
    if limits is not None:
        if not isinstance(limits, dict) or set(limits) != ROLES:
            raise ValueError("height limits must specify every known role")
        for key, value in limits.items():
            _number(value, key, 0.15, 2)

    if set(cfg["gap_viewport_ratios"]) != TRANSITION_KINDS:
        raise ValueError("gap profile keys differ")
    for key, value in cfg["gap_viewport_ratios"].items():
        _number(value, key, 0, 1)

    for key in ("rule_width_ratio", "memory_edge_ratio", "ending_edge_ratio"):
        _number(cfg[key], key, 0, 0.1)
    for key in ("present_paper", "memory_paper", "rule_color"):
        ImageColor.getrgb(cfg[key])

    if not isinstance(panels, list) or not panels:
        raise ValueError("Need ordered panels")
    if any(not isinstance(panel, dict) for panel in panels):
        raise ValueError("Each panel must be an object")

    ids = [panel.get("id") for panel in panels]
    if (
        any(not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", identifier) for identifier in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError("Panel IDs must be unique safe filenames")
    if expected_ids is not None and ids != list(expected_ids):
        raise ValueError("Panel order/coverage changed")

    story = [panel for panel in panels if panel.get("role") != "card"]
    if not story:
        raise ValueError("No story panels")
    if story[-1].get("time_layer") != "present":
        raise ValueError("Unclosed memory; explicit return required")

    decisions = []
    master_view_height = vh * width / vw
    for index, panel in enumerate(panels):
        role = panel.get("role")
        time_layer = panel.get("time_layer")
        if role not in ROLES:
            raise ValueError("Unknown narrative role")
        if time_layer not in {"present", "memory"}:
            raise ValueError("Missing time_layer")
        if time_layer == "memory" and not panel.get("memory_group"):
            raise ValueError("Memory requires a group")

        link = panel.get("link_after")
        if link not in {"continuous", "beat", "scene_change", "ending"}:
            raise ValueError("Unknown link_after")
        align = panel.get("alignment", "center")
        if align not in {"left", "center", "right"}:
            raise ValueError("Unknown alignment")
        emphasis = panel.get("emphasis", "none")
        if emphasis not in {"none", "contact", "shock"}:
            raise ValueError("Unknown emphasis")

        source_w = _number(panel.get("source_width"), "source_width", 1, 50000)
        source_h = _number(panel.get("source_height"), "source_height", 1, 50000)
        role_width = round(width * cfg["width_ratios"][role])
        art_w = role_width
        # Fit the whole source within an explicit mobile reading budget. No crop,
        # stretch, or inferred camera change; legacy profiles retain their old output.
        if limits is not None and role != "card":
            art_w = min(art_w, max(1, math.floor(master_view_height * limits[role] * source_w / source_h)))
        art_h = max(1, round(source_h * art_w / source_w))
        x = 0 if align == "left" else (width - art_w if align == "right" else (width - art_w) // 2)

        top = panel.get("header_height", 0)
        bottom = panel.get("footer_height", 0)
        if any(type(v) is not int or v < 0 for v in (top, bottom)):
            raise ValueError("Header/footer allocations must be nonnegative integers")

        warnings = []
        paper = cfg["memory_paper"] if time_layer == "memory" else cfg["present_paper"]
        if time_layer == "memory" and cfg["memory_edge_ratio"] > 0:
            edge = "soft"
        elif emphasis in {"contact", "shock"}:
            edge = "hairline"
        else:
            edge = "none"

        fade = round(art_w * cfg["memory_edge_ratio"]) if edge == "soft" else 0
        safe = panel.get("edge_safe_box")
        if safe is not None:
            _box(safe, "edge_safe_box")
        if edge == "soft":
            if safe is None:
                fade = 0
                warnings.append("edge_softening_requires_reviewed_safe_box")
            else:
                sx, sy, bw, bh = _box(safe, "edge_safe_box")
                clearance = min(sx * art_w, sy * art_h, (1 - sx - bw) * art_w, (1 - sy - bh) * art_h)
                fade = min(fade, max(0, math.floor(clearance)))
                if fade == 0:
                    warnings.append("edge_softening_disabled_to_protect_boundary_content")

        nxt = panels[index + 1] if index + 1 < len(panels) else None
        transition = link
        if nxt and role != "card" and nxt.get("role") != "card" and time_layer != nxt.get("time_layer"):
            transition = "memory_enter" if nxt.get("time_layer") == "memory" else "memory_exit"
        elif (
            nxt
            and time_layer == "memory"
            and nxt.get("time_layer") == "memory"
            and panel.get("memory_group") != nxt.get("memory_group")
        ):
            transition = "scene_change"

        gap = round(master_view_height * cfg["gap_viewport_ratios"][transition]) if nxt else 0
        next_paper = (cfg["memory_paper"] if nxt.get("time_layer") == "memory" else cfg["present_paper"]) if nxt else paper
        if nxt and paper != next_paper:
            gradient = [paper, next_paper]
        elif time_layer == "memory" and nxt:
            gradient = [paper, paper]
        else:
            gradient = None

        bottom_fade = 0
        if link == "ending" and role == "reveal":
            bottom_fade = round(art_w * cfg["ending_edge_ratio"])
            edge = "ending_soft"
            if safe is not None:
                sy = _box(safe, "edge_safe_box")[1]
                bh = safe[3]
                bottom_fade = min(bottom_fade, max(0, math.floor((1 - sy - bh) * art_h)))
            else:
                bottom_fade = 0
                warnings.append("ending_softening_requires_reviewed_safe_box")

        panel_height = max(260, top + art_h + bottom) if role != "card" else top + art_h + bottom
        decisions.append(
            {
                "id": panel["id"],
                "role": role,
                "time_layer": time_layer,
                "paper": paper,
                "canvas_width": width,
                "rule_color": cfg["rule_color"],
                "art_width": art_w,
                "art_height": art_h,
                "x": x,
                "top": top,
                "height": panel_height,
                "edge": edge,
                "edge_pixels": fade,
                "bottom_fade_pixels": bottom_fade,
                "rule_width": max(1, round(art_w * cfg["rule_width_ratio"])) if edge == "hairline" else 0,
                "transition_after": transition,
                "gap_after": gap,
                "gap_gradient_after": gradient,
                "warnings": warnings,
                "evidence_rules": ["L01", "L02", "L03", "L04"],
                "reason": (
                    f"role={role}; time={time_layer}; emphasis={emphasis}; "
                    f"next_transition={transition}; width={art_w}/{role_width}; full_source_preserved"
                ),
            }
        )

    # Optional suspense constraint is explicit story intent, not a universal rhythm.
    for index, panel in enumerate(panels[1:], 1):
        if panel.get("reveal_requires_scroll"):
            if panel.get("reveal_after") != panels[index - 1]["id"]:
                raise ValueError("Reveal dependency must be the preceding panel")
            before = decisions[index - 1]
            minimum = math.ceil(master_view_height / 2 - before["height"] / 2 + 32)
            before["gap_after"] = max(before["gap_after"], minimum)
            before["reason"] += "; preserve explicit reveal stopping window"

    y = 0
    for decision in decisions:
        decision["y"] = y
        y += decision["height"] + decision["gap_after"]

    return {
        "schema_version": 1,
        "profile": cfg,
        "panels": decisions,
        "height": y,
        "expected_ids": ids,
        "automatic_visual_quality": "not_assessed",
        "human_approval": "pending",
    }
