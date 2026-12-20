# SPDX-License-Identifier: MIT
"""Allow running the unified CLI via `python -m src <command>`."""
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
