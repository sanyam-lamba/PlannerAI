"""Central logging configuration for PlannerAI.

Call `configure_logging()` once from an entrypoint script. Individual
modules just do `logger = logging.getLogger(__name__)` and inherit
this configuration automatically.
"""
from __future__ import annotations

import logging


def configure_logging(level: int = logging.INFO) -> None:
    """Set up a consistent console log format across the whole project."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
