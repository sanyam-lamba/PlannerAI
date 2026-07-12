"""Extract structured CRM data from a finished call transcript.

This is the one place in the project where the LLM does structured
extraction instead of open conversation, so it uses its own prompt
(build_extraction_prompt) rather than reusing agent/prompts.py, which
is built for turn-by-turn conversational replies.
"""
from __future__ import annotations

from datetime import date

from src.agent.conversation import ConversationState
from src.crm.models import CallStatus, Qualification
from src.llm.client import LLMClient
from src.llm.schemas import EXTRACTION_JSON_SCHEMA, CallResult

SCHEMA_NAME = "call_result"


class ExtractionError(Exception):
    """Raised when the LLM's structured output can't be turned into a CallResult."""


def build_extraction_prompt(state: ConversationState, call_date: date) -> str:
    """Assemble the prompt used to extract structured data from a transcript.

    Args:
        state: The finished conversation (state.history is the transcript).
        call_date: The date the call took place, used to resolve
            relative dates the lead mentioned (e.g. "tomorrow").

    Returns:
        The complete prompt string to send to the LLM.
    """
    transcript_text = "\n".join(
        f"{turn['role'].upper()}: {turn['content']}" for turn in state.history
    )

    return f"""# Task
You are reviewing a completed sales call transcript between Aanya, an AI wedding concierge for PlannerAI, and a lead named {state.lead.name}. Read the full transcript below and extract structured information about how the call went. You are not part of the conversation, you are analyzing it after the fact.

# Call date
This call took place on {call_date.isoformat()}, a {call_date.strftime("%A")}. Use the weekday given here, not just the date, to resolve any relative dates mentioned in the transcript (for example "tomorrow" or "this Friday") to absolute dates. Work out the day-of-week arithmetic carefully: "this Friday" means the next occurrence of Friday after the call date above.

# Transcript
{transcript_text}

# What to extract
- qualification: "Qualified" if the lead has a genuine wedding-planning need PlannerAI can serve (a real event, a plausible timeline, and either a stated budget or clear willingness to engage further). "Not Qualified" if they're a clear mismatch (no real event, hostile, wrong kind of service entirely). "Unclear" if the call ended before enough was learned to tell either way.
- summary: One to two sentences describing what happened and the outcome, written for a busy sales manager skimming a CRM, not a transcript recap.
- requirements: What the lead said they actually need (vendor categories, guest count, location, style), in their own terms. Empty string if nothing concrete was shared.
- objections: Any pushback, hesitation, or concerns the lead raised. Empty string if none came up.
- follow_up_date: An ISO date (YYYY-MM-DD) if the lead was interested but didn't commit today and a follow-up makes sense, otherwise null. If meeting_datetime below is set, leave this null too, a lead with a booked meeting doesn't also need a separate follow-up.
- meeting_datetime: "YYYY-MM-DD HH:MM" in 24-hour time, ONLY if both sides explicitly confirmed a specific date and time for a consultation. If a time was proposed but never confirmed by the lead, use null, do not guess.

Only use information actually present in the transcript. Do not invent details that weren't said. If the lead only engaged briefly or ambiguously, prefer "Unclear" over "Qualified" and leave follow_up_date null rather than guessing a reasonable-sounding one.
"""


def extract_call_result(
    state: ConversationState, llm_client: LLMClient, call_date: date | None = None
) -> CallResult:
    """Turn a finished conversation into a structured CallResult.

    Args:
        state: The finished conversation. state.opted_out is used
            directly for Status rather than re-derived by the LLM,
            since it's already known with certainty from Phase 4.
        llm_client: LLM client used for the extraction call.
        call_date: The date the call took place. Defaults to today.

    Returns:
        A CallResult ready to be written to the Excel CRM.

    Raises:
        ExtractionError: if the LLM's output can't be validated into
            a CallResult (e.g. an unexpected qualification value).
    """
    call_date = call_date or date.today()

    # Real testing showed the model will fabricate a plausible-sounding
    # summary and even mark a lead Qualified from a transcript where
    # they never actually said anything (call ended right after the
    # greeting). There is nothing to extract in that case, so skip the
    # LLM call entirely rather than trust it not to invent content.
    if not any(turn["role"] == "user" for turn in state.history):
        return CallResult(
            status=CallStatus.OPTED_OUT if state.opted_out else CallStatus.COMPLETED,
            qualification=Qualification.UNCLEAR,
            summary="Call ended before the lead said anything in response.",
            requirements="",
            objections="",
            follow_up_date=None,
            meeting_datetime=None,
        )

    prompt = build_extraction_prompt(state, call_date)

    raw = llm_client.generate_structured(
        messages=[{"role": "system", "content": prompt}],
        json_schema=EXTRACTION_JSON_SCHEMA,
        schema_name=SCHEMA_NAME,
    )

    try:
        qualification = Qualification(raw["qualification"])
    except (KeyError, ValueError) as error:
        raise ExtractionError(f"Invalid qualification in LLM output: {raw!r}") from error

    status = CallStatus.OPTED_OUT if state.opted_out else CallStatus.COMPLETED

    return CallResult(
        status=status,
        qualification=qualification,
        summary=raw.get("summary", ""),
        requirements=raw.get("requirements", ""),
        objections=raw.get("objections", ""),
        follow_up_date=raw.get("follow_up_date"),
        meeting_datetime=raw.get("meeting_datetime"),
    )
