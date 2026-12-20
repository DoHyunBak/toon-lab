# SPDX-License-Identifier: MIT
"""Unified local CLI for toon_lab (`python -m src` / `toon-lab`).

Subcommands dispatch lazily so `doctor`, `init`, `setup-fonts`, `skills`, and
`release` remain usable even before Pillow is installed. Never calls image
models or grants legal/editorial approval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


FACTORY_COMMANDS = {
    "doctor": "Check local Python, Pillow, Pretendard font, and workspace readiness",
    "prepare": "Prepare cut briefs and chunks from an episode TXT/JSON",
    "next": "Return the next actionable workflow step for a job",
    "import": "Import and version a locally generated panel image",
    "build": "Letter Korean dialogue and stitch 800px vertical PNGs",
    "status": "Inspect cut import, output, and review status",
    "review": "Read or submit an observed 7-criterion visual review",
    "adopt-workflow": "Bind verified input rights/license evidence to a job",
    "plagiarism": "Run scoped Jev similarity screening (external API)",
    "plagiarism-review": "Submit observed review for similarity screening",
    "legal-check": "Run scoped Jev legal-risk QA (external API)",
    "legal-review": "Submit observed review for legal-risk QA",
}

TOOL_COMMANDS = {
    "demo": ("src.demo", "Run the 10-cut offline placeholder demo"),
    "format-script": ("src.script_formatter", "Convert TXT/JSON script into 2-page batches"),
    "render-bubbles": ("src.bubble_renderer", "Render Korean speech balloons onto a single image"),
    "stitch": ("src.webtoon_stitcher", "Stitch cuts into full_strip.png and gutter-safe slices"),
    "layout": ("tools.apply_layout_policy", "Apply semantic layout JSON to existing artwork"),
    "build-layout": ("tools.build_layout_job", "Bind semantic layout assembly to a factory job"),
    "compile-batch": ("tools.compile_production_batch", "Compile sequence context and briefs locally"),
    "package": ("tools.package_webtoon", "Build a notice-first internal review package with read.html"),
    "compress": ("compress_png", "Losslessly recompress PNG IDAT chunks with verification"),
    "watermark": ("tools.mark_review", "Embed or verify experimental keyed provenance marks"),
    "setup-fonts": ("tools.setup_open_fonts", "Download or verify pinned official Pretendard fonts"),
    "skills": ("tools.install_workflow_skills", "Check or install repo-local workflow skills"),
    "release": ("tools.public_release", "Check, export, or verify source-only release payloads"),
}

_CHAR_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


def _parse_character_specs(specs: list[str]) -> dict[str, dict[str, object]]:
    characters: dict[str, dict[str, object]] = {}
    for raw in specs:
        identifier, separator, description = raw.partition("=")
        identifier = identifier.strip()
        description = description.strip()
        if not separator or not _CHAR_ID.fullmatch(identifier) or not description:
            raise ValueError(
                f"Invalid --character value {raw!r}; expected ID=DESCRIPTION "
                "(ASCII alphanumeric ID, nonempty description)"
            )
        if identifier in characters:
            raise ValueError(f"Duplicate character ID: {identifier}")
        characters[identifier] = {"description": description, "reference_images": []}
    return characters


def init_workspace(
    output_dir: str | Path,
    *,
    title: str | None = None,
    cuts: int | None = None,
    characters: dict[str, dict[str, object]] | None = None,
    genre: str | None = None,
) -> dict[str, object]:
    """Create a fresh starter episode directory without overwriting existing files."""
    preset = None
    if genre is not None:
        from .genre_presets import get_genre

        preset = get_genre(genre)
    resolved_title = title if title is not None else (str(preset["episode"]["title"]) if preset else "새 에피소드")
    resolved_cuts = cuts if cuts is not None else (len(preset["episode"]["cuts"]) if preset else 4)
    if not isinstance(resolved_title, str) or not resolved_title.strip():
        raise ValueError("title must be a nonempty string")
    if isinstance(resolved_cuts, bool) or not isinstance(resolved_cuts, int) or not 1 <= resolved_cuts <= 100:
        raise ValueError("cuts must be an integer between 1 and 100")

    target = Path(output_dir)
    for candidate in (target, *target.parents):
        if candidate.is_symlink() or (hasattr(candidate, "is_junction") and candidate.is_junction()):
            raise ValueError(f"Refusing linked path: {candidate}")
    target = target.resolve()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise FileExistsError(f"Target directory must be new or empty: {target}")

    if preset is not None and cuts is None:
        character_map = dict(preset["characters"])
        if characters:
            character_map.update(characters)
        episode = dict(preset["episode"])
        episode["title"] = resolved_title.strip()
    else:
        character_map = characters or (dict(preset["characters"]) if preset else {})
        character_ids = list(character_map)
        episode = {
            "title": resolved_title.strip(),
            "anti_ai_craft": True,
            "generation_input_mode": "text_only",
            "cuts": [
                {
                    "id": f"cut_{index:03d}",
                    "description": f"장면 {index}의 행동, 배경, 인물 시선을 여기에 작성하세요.",
                    "prompt": "수작업 펜선과 매트 2톤 셀 채색. 글자·말풍선·보케 남발 없이 상단 대사 여백을 확보한다.",
                    "camera": {"shot": "MS", "angle": "eye-level", "lens": "50mm", "position": "front"},
                    "characters": character_ids if index == 1 else [],
                    "dialogue": [
                        {
                            "speaker": character_ids[0] if character_ids else "",
                            "text": f"{index}번째 컷 대사를 입력하세요.",
                            "type": "normal",
                            "position": "top-left",
                        }
                    ],
                }
                for index in range(1, resolved_cuts + 1)
            ],
        }
        if preset is not None:
            episode["genre"] = preset["slug"]

    target.mkdir(parents=True, exist_ok=True)
    created: list[str] = []

    episode_path = target / "episode.json"
    episode_path.write_text(json.dumps(episode, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    created.append(str(episode_path))

    characters_path = None
    if character_map:
        characters_path = target / "characters.json"
        characters_path.write_text(
            json.dumps({"characters": character_map}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        created.append(str(characters_path))

    evidence_path = target / "evidence.md"
    evidence_text = (
        "# 입력 권한 및 제작 조건 확인 (미작성)\n\n"
        "- 원고 출처 및 이용 권한: <실제 확인 내용을 작성>\n"
        "- 사용 이미지 도구 및 이용 조건: <실제 도구·모델·허용 전송 범위를 작성>\n"
        "- 폰트 라이선스: Pretendard v1.3.9 (SIL OFL 1.1)\n"
        "- 미해결 보류 사항: <없으면 '없음'으로 명시>\n"
    )
    evidence_path.write_text(evidence_text, encoding="utf-8")
    evidence_sha = hashlib.sha256(evidence_path.read_bytes()).hexdigest()
    created.append(str(evidence_path))

    workflow_path = target / "workflow.template.json"
    workflow_template = {
        "version": "workflow-reviewed-v1",
        "legal_review_trigger": "workflow_changes_or_rights_reports",
        "reviewer": "<ACTUAL_REVIEWER>",
        "rights_basis": "<MANUSCRIPT_AND_INPUT_RIGHTS>",
        "license_conditions": "<ACTUAL_TOOL_AND_FONT_CONDITIONS>",
        "permitted_external_processing": "<ACTUAL_TOOL_AND_ALLOWED_TEXT_SCOPE>",
        "review_scope": f"{resolved_title.strip()} ({len(episode['cuts'])} cuts, local draft)",
        "holds": ["Replace template placeholders and recalculate evidence sha256 after filling evidence.md"],
        "evidence": [{"path": str(evidence_path), "sha256": evidence_sha}],
    }
    workflow_path.write_text(json.dumps(workflow_template, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    created.append(str(workflow_path))

    job_dir = target / "job"
    char_arg = f' --characters "{characters_path}"' if characters_path else ""
    return {
        "status": "initialized",
        "genre": preset["slug"] if preset else None,
        "anti_ai_craft": bool(episode.get("anti_ai_craft", True)),
        "workspace": str(target),
        "created": created,
        "next_steps": [
            f"1. Edit {episode_path} and {evidence_path}.",
            f'2. Run: python -m src prepare "{episode_path}" --output-dir "{job_dir}"{char_arg}',
            f"3. Fill {workflow_path} (clear holds & update evidence sha256) then run adopt-workflow.",
            f'4. Run: python -X utf8 -m src next "{job_dir}"',
        ],
    }


def _run_init(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="toon-lab init",
        description="Scaffold a fresh episode workspace with episode.json and workflow templates",
    )
    parser.add_argument("output_dir", type=Path, help="New directory under workspace/local/ (never overwritten)")
    parser.add_argument("--genre", help="Optional starter genre preset (see `python -m src genres`)")
    parser.add_argument("--title", default=None, help="Episode title override")
    parser.add_argument("--cuts", type=int, default=None, help="Number of starter cuts (1..100)")
    parser.add_argument(
        "--character",
        action="append",
        default=[],
        metavar="ID=DESCRIPTION",
        help="Add or override a fixed character description (repeatable)",
    )
    args = parser.parse_args(argv)
    try:
        characters = _parse_character_specs(args.character)
        result = init_workspace(
            args.output_dir,
            title=args.title,
            cuts=args.cuts,
            characters=characters or None,
            genre=args.genre,
        )
    except (OSError, ValueError) as error:
        parser.exit(2, f"init failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _run_genres(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="toon-lab genres",
        description="List built-in anti-AI-look webtoon genre starter presets",
    )
    parser.parse_args(argv)
    from .genre_presets import list_genres

    print(json.dumps({"genres": list_genres()}, ensure_ascii=False, indent=2))
    return 0


def _run_providers(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="toon-lab providers",
        description="Inspect configured cloud API and local image generation providers without network calls",
    )
    parser.parse_args(argv)
    from .image_providers import provider_readiness

    print(json.dumps(provider_readiness(), ensure_ascii=False, indent=2))
    return 0


def _run_generate(argv: list[str]) -> int:
    from .image_providers import EXECUTABLE_PROVIDERS, generate_cut

    parser = argparse.ArgumentParser(
        prog="toon-lab generate",
        description="Generate one panel via a cloud API or local image model while respecting all factory gates",
    )
    parser.add_argument("job", type=Path, help="Prepared factory job directory")
    parser.add_argument("cut_id", help="Cut ID from job.json")
    parser.add_argument("--provider", choices=list(EXECUTABLE_PROVIDERS), required=True)
    parser.add_argument(
        "--allow-external-api",
        action="store_true",
        help="Required explicit confirmation for external cloud APIs (openai, gemini)",
    )
    parser.add_argument(
        "--allow-remote-local",
        action="store_true",
        help="Allow non-loopback HTTPS endpoint for local-* HTTP providers",
    )
    parser.add_argument("--model", help="Model or checkpoint identifier")
    parser.add_argument("--base-url", help="Custom API/server base URL")
    parser.add_argument("--size", help="Explicit WxH size override for OpenAI-compatible APIs")
    parser.add_argument("--quality", help="Optional quality tier for OpenAI-compatible APIs")
    parser.add_argument("--workflow", type=Path, help="User-supplied ComfyUI API workflow JSON (for local-comfy)")
    parser.add_argument(
        "--cmd-arg",
        action="append",
        default=[],
        help="Repeatable argv token for local-cmd (must include {output}; supports {prompt_file}, {width}, {height}, {seed})",
    )
    parser.add_argument("--cmd-json", type=Path, help="JSON file containing a command argv list for local-cmd")
    parser.add_argument("--negative-prompt", default="", help="Optional negative prompt for local-comfy / local-a1111")
    parser.add_argument("--steps", type=int, default=24, help="Sampling steps for local-a1111")
    parser.add_argument("--cfg-scale", type=float, default=6.5, help="CFG scale for local-a1111")
    parser.add_argument("--seed", type=int, default=1, help="Seed for local-comfy / local-a1111 / local-cmd")
    parser.add_argument("--timeout", type=float, default=180.0, help="Request or command timeout in seconds")
    parser.add_argument("--auto-import", action="store_true", help="Import the verified PNG directly into the job")
    parser.add_argument("--replace", action="store_true", help="Allow --auto-import to replace an existing cut version")
    args = parser.parse_args(argv)
    try:
        command = list(args.cmd_arg)
        if args.cmd_json is not None:
            if command:
                raise ValueError("Use either --cmd-arg or --cmd-json, not both")
            loaded = json.loads(args.cmd_json.read_text(encoding="utf-8-sig"))
            command = loaded.get("command", loaded) if isinstance(loaded, dict) else loaded
        result = generate_cut(
            args.job,
            args.cut_id,
            provider=args.provider,
            allow_external_api=args.allow_external_api,
            allow_remote_local=args.allow_remote_local,
            model=args.model,
            base_url=args.base_url,
            size=args.size,
            quality=args.quality,
            workflow_path=args.workflow,
            command=command or None,
            negative_prompt=args.negative_prompt,
            steps=args.steps,
            cfg_scale=args.cfg_scale,
            seed=args.seed,
            timeout=args.timeout,
            auto_import=args.auto_import,
            replace=args.replace,
        )
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"generate failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _run_hash_file(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="toon-lab hash-file",
        description="Print the lowercase SHA-256 hex digest of a local file",
    )
    parser.add_argument("path", type=Path, help="Local file path")
    args = parser.parse_args(argv)
    try:
        target = args.path.resolve()
        if not target.is_file():
            raise FileNotFoundError(f"File not found: {target}")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
    except OSError as error:
        parser.exit(2, f"hash-file failed: {error}\n")
    print(json.dumps({"path": str(target), "sha256": digest}, ensure_ascii=False, indent=2))
    return 0


def _run_measure_balloon(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="toon-lab measure-balloon",
        description="Measure exact pixel and normalized dimensions for an editorial balloon, narration, or SFX",
    )
    parser.add_argument("text", help="Korean dialogue text (use \\n for explicit line breaks)")
    parser.add_argument("--type", dest="kind", choices=["normal", "thought", "shout", "narration", "sfx"], default="normal")
    parser.add_argument("--variant", choices=["B", "C"], default="B")
    parser.add_argument("--font-size", type=int)
    parser.add_argument("--weight", choices=["regular", "bold"])
    parser.add_argument("--font", type=Path)
    parser.add_argument("--canvas-width", type=int, default=800)
    parser.add_argument("--panel-height", type=int)
    parser.add_argument("--angle", type=float, default=0)
    parser.add_argument("--tracking", type=float, default=0)
    parser.add_argument("--halo", type=float, default=1.0)
    args = parser.parse_args(argv)
    from .layout_scaffold import measure_dialogue_entry

    try:
        result = measure_dialogue_entry(
            args.text.replace("\\n", "\n"),
            kind=args.kind,
            variant=args.variant,
            font_size=args.font_size,
            weight=args.weight,
            font_path=args.font,
            canvas_width=args.canvas_width,
            panel_height=args.panel_height,
            angle=args.angle,
            tracking=args.tracking,
            halo=args.halo,
        )
    except (OSError, ValueError) as error:
        parser.exit(2, f"measure-balloon failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _run_layout_plan(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="toon-lab layout-plan",
        description="Scaffold or refresh an editorial semantic layout JSON from an imported job",
    )
    parser.add_argument("job", type=Path, help="Factory job directory with all raw cuts imported")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path, help="Write a fresh starter layout JSON (never overwrites)")
    mode.add_argument("--update", type=Path, help="Refresh measurements & validate an existing layout JSON")
    parser.add_argument("--canvas-width", type=int, default=800)
    parser.add_argument("--font-size", type=int, default=32)
    parser.add_argument("--variant", choices=["B", "C"], default="B")
    parser.add_argument("--font", type=Path)
    args = parser.parse_args(argv)
    from .layout_scaffold import scaffold_layout_from_job, sync_layout_file

    try:
        if args.output is not None:
            result = scaffold_layout_from_job(
                args.job,
                args.output,
                canvas_width=args.canvas_width,
                font_size=args.font_size,
                default_variant=args.variant,
                font_path=args.font,
            )
        else:
            result = sync_layout_file(args.job, args.update, font_path=args.font)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"layout-plan failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _build_help_text() -> str:
    lines = [
        "usage: toon-lab <command> [args...]",
        "",
        "Local webtoon lettering, layout, vertical assembly, and review CLI.",
        "",
        "Quick start & setup:",
        "  doctor             " + FACTORY_COMMANDS["doctor"],
        "  providers          Inspect configured cloud API and local image model backends",
        "  setup-fonts        " + TOOL_COMMANDS["setup-fonts"][1],
        "  init               Scaffold a fresh episode workspace (supports --genre)",
        "  genres             List built-in anti-AI-look webtoon genre starter presets",
        "  hash-file          Print lowercase SHA-256 hex digest of a local file",
        "  demo               " + TOOL_COMMANDS["demo"][1],
        "  skills             " + TOOL_COMMANDS["skills"][1],
        "",
        "Episode factory workflow:",
        "  generate           Generate a cut via cloud API or local image model (opt-in)",
        "  measure-balloon    Measure exact B/C balloon, narration, or SFX pixel dimensions",
        "  layout-plan        Scaffold or refresh an editorial semantic layout JSON",
    ]
    for name in (
        "prepare",
        "next",
        "import",
        "build",
        "status",
        "review",
        "adopt-workflow",
        "plagiarism",
        "plagiarism-review",
        "legal-check",
        "legal-review",
    ):
        lines.append(f"  {name:<18} {FACTORY_COMMANDS[name]}")
    lines.append("")
    lines.append("Standalone pipeline & release tools:")
    for name in (
        "format-script",
        "render-bubbles",
        "stitch",
        "layout",
        "build-layout",
        "compile-batch",
        "package",
        "compress",
        "watermark",
        "release",
    ):
        lines.append(f"  {name:<18} {TOOL_COMMANDS[name][1]}")
    lines.extend(["", "Run `toon-lab <command> --help` (or `python -m src <command> --help`) for command options."])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass

    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        if len(args) > 1 and args[0] == "help":
            return main([args[1], "--help"])
        print(_build_help_text())
        return 0

    command, rest = args[0], args[1:]
    if command == "init":
        return _run_init(rest)
    if command == "genres":
        return _run_genres(rest)
    if command == "providers":
        return _run_providers(rest)
    if command == "generate":
        return _run_generate(rest)
    if command == "hash-file":
        return _run_hash_file(rest)
    if command == "measure-balloon":
        return _run_measure_balloon(rest)
    if command == "layout-plan":
        return _run_layout_plan(rest)

    if command in FACTORY_COMMANDS:
        from . import factory

        return int(factory.main([command, *rest]) or 0)

    if command in TOOL_COMMANDS:
        module_name, _ = TOOL_COMMANDS[command]
        import importlib

        try:
            module = importlib.import_module(module_name)
        except ImportError as error:
            print(
                f"{command} failed: {error}. Install dependencies with: python -m pip install -r requirements.txt",
                file=sys.stderr,
            )
            return 2
        result = module.main(rest)
        return int(result or 0)

    print(f"toon-lab: unknown command {command!r}\n", file=sys.stderr)
    print(_build_help_text(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
