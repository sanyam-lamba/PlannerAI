"""Structured output contract for post-call extraction.

CallResult mirrors the mutable fields of crm.models.Lead (everything
except identity fields like name/phone) so Phase 6's Excel writer can
assign it onto a row with no further translation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.crm.models import CallStatus, Qualification

# Sent to the OpenAI Responses API to force the model's reply into
# exactly this shape. Status is deliberately excluded here: it's
# computed in code from ConversationState.opted_out (a fact we already
# know for certain), not re-derived by the LLM from the transcript.
EXTRACTION_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "qualification": {
            "type": "string",
            "enum": [
                Qualification.QUALIFIED.value,
                Qualification.NOT_QUALIFIED.value,
                Qualification.UNCLEAR.value,
            ],
        },
        "summary": {"type": "string"},
        "requirements": {"type": "string"},
        "objections": {"type": "string"},
        "follow_up_date": {"type": ["string", "null"]},
        "meeting_datetime": {"type": ["string", "null"]},
    },
    "required": [
        "qualification",
        "summary",
        "requirements",
        "objections",
        "follow_up_date",
        "meeting_datetime",
    ],
    "additionalProperties": False,
}


@dataclass
class CallResult:
    """Structured outcome of one finished sales call."""

    status: CallStatus
    qualification: Qualification
    summary: str
    requirements: str
    objections: str
    follow_up_date: Optional[str]
    meeting_datetime: Optional[str]
