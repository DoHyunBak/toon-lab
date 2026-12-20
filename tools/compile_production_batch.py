# SPDX-License-Identifier: MIT
"""Compile an entire sequence locally; never generate, import, or approve artwork."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.production_control import CORRECTION, compile_context


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--briefs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.output.exists():
            raise FileExistsError("Preserve previous batch")
        context_bytes = args.context.read_bytes()
        states = compile_context(args.episode.read_bytes(), json.loads(context_bytes))
        rows = []
        for cut_id, state in states.items():
            brief = (args.briefs / (cut_id + ".txt")).read_text(encoding="utf-8")
            sections = brief.split(CORRECTION)
            # Preserve the newest correction only; prior instructions remain in history.
            normalized = sections[0].rstrip()
            if len(sections) > 1:
                normalized += CORRECTION + sections[-1].strip()
            text = normalized + "\n" + state + "\n"
            rows.append(
                {
                    "id": cut_id,
                    "brief": text,
                    "sha256": hashlib.sha256(text.encode()).hexdigest(),
                    "old_correction_blocks": len(sections) - 1,
                    "current_correction_blocks": text.count(CORRECTION),
                }
            )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "status": "prepared_not_generated_not_approved",
            "context_sha256": hashlib.sha256(context_bytes).hexdigest(),
            "scenes": rows,
        }
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"compile_production_batch failed: {error}\n")
    print(json.dumps({"scenes": len(rows), "output": str(args.output), "model_calls": 0}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
