"""Conversation stage definitions for the PlannerAI sales agent.

Kept in its own module, separate from conversation.py and prompts.py,
so both of those can import ConversationStage without a circular
dependency between them.
"""
from __future__ import annotations

from enum import Enum


class ConversationStage(str, Enum):
    """Where the call currently is, used to select prompt guidance."""

    GREETING = "greeting"
    QUALIFYING = "qualifying"
    ADVISING = "advising"
    CLOSING = "closing"
    ENDED = "ended"
