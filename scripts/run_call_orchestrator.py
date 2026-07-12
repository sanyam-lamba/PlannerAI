"""Dispatch a simulated call for every Pending lead, one at a time.

Requires two things already running before you start this:
    1. livekit-server --dev                         (in one terminal)
    2. python scripts/run_livekit_worker.py dev      (in another terminal)

This script serves the browser client (web_client/index.html) locally
and, for each Pending lead, prints a URL to open and role-play that
lead. It waits for each call to finish (the worker writes the result
to data/leads.xlsx itself) before moving to the next one.

Usage:
    python scripts/run_call_orchestrator.py
"""
from __future__ import annotations

import asyncio
import functools
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from config.logging_config import configure_logging
from src.calling.call_orchestrator import run_all_pending_calls

WEB_CLIENT_DIR = Path(__file__).resolve().parent.parent / "web_client"
WEB_CLIENT_PORT = 8000


def _start_web_client_server() -> None:
    """Serve web_client/ locally in a background thread (daemon, dies with the process)."""
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(WEB_CLIENT_DIR))
    server = ThreadingHTTPServer(("localhost", WEB_CLIENT_PORT), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"Serving call client at http://localhost:{WEB_CLIENT_PORT}/index.html")


def main() -> None:
    """Serve the web client and dispatch calls for every Pending lead."""
    configure_logging()
    _start_web_client_server()
    asyncio.run(run_all_pending_calls())


if __name__ == "__main__":
    main()
