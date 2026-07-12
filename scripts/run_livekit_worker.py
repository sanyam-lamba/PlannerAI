"""Run the LiveKit Agents worker for PlannerAI.

Leave this running in its own terminal, it registers with the local
LiveKit server and waits for jobs. scripts/run_call_orchestrator.py
dispatches jobs to it, one per Pending lead.

Requires the LiveKit dev server running locally:
    livekit-server --dev

Usage:
    python scripts/run_livekit_worker.py dev
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.calling.livekit_worker import main

if __name__ == "__main__":
    main()
