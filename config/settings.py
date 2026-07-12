"""Central paths and constants shared across PlannerAI modules.

Keeping these in one place means Phase 2's reader, Phase 6's writer,
and Phase 8's orchestrator all point at the same Excel file without
duplicating (and risking drifting) the path string.
"""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LEADS_FILE_PATH = PROJECT_ROOT / "data" / "leads.xlsx"
ENV_FILE_PATH = PROJECT_ROOT / ".env"


def _load_dotenv(path: Path = ENV_FILE_PATH) -> None:
    """Load KEY=VALUE lines from a .env file into os.environ, if present.

    A small hand-rolled loader instead of the python-dotenv package,
    since it isn't part of this project's locked dependency list.
    """
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()
