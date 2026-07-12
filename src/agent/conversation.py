"""Conversation flow controller for a single PlannerAI sales call.

Owns the turn-by-turn state (stage, transcript) and decides *when* the
call moves between stages or ends. It does not decide *what* to say,
that's the LLM's job, guided by the stage-specific instructions built
in prompts.py. Keeping these separate means the flow logic here stays
simple and testable without needing to parse or interpret LLM output.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from src.agent.prompts import END_CALL_MARKER, build_system_prompt
from src.agent.stages import ConversationStage
from src.crm.models import Lead
from src.llm.client import LLMClient

# Turn thresholds are a simple, deterministic way to move the call
# forward without a second LLM call just to classify "are we done
# qualifying yet?". Tune these if calls feel rushed or drag on too long.
TURNS_BEFORE_ADVISING = 4
TURNS_BEFORE_CLOSING = 4
MAX_TOTAL_USER_TURNS = 16

# The LLM's own {END_CALL_MARKER} in prompts.py is the primary signal
# for "the call is over" (it knows whether it just asked a question or
# just said goodbye; turn counts and keywords don't). This is only a
# last-resort safety net in case the model never emits the marker, so
# it's deliberately generous rather than tight.
MAX_TURNS_IN_CLOSING = 8

_OPT_OUT_PHRASES = ("remove me", "stop calling", "don't call", "do not call")


@dataclass
class ConversationState:
    """Everything needed to continue or resume one call."""

    lead: Lead
    stage: ConversationStage = ConversationStage.GREETING
    history: list[dict[str, str]] = field(default_factory=list)
    user_turns_in_stage: int = 0
    total_user_turns: int = 0
    opted_out: bool = False


def start_conversation(lead: Lead, llm_client: LLMClient) -> ConversationState:
    """Begin a new call: create state and get the agent's opening line.

    Args:
        lead: The lead being called.
        llm_client: LLM client used to generate the greeting.

    Returns:
        The new ConversationState, with the greeting already appended
        to `history` as the first assistant message.
    """
    state = ConversationState(lead=lead)
    raw_reply = _generate_agent_reply(state, llm_client)
    opening_line, _ = _strip_end_marker(raw_reply)
    state.history.append({"role": "assistant", "content": opening_line})
    return state


def continue_conversation(
    state: ConversationState, user_message: str, llm_client: LLMClient
) -> str:
    """Advance the call by one turn given the user's latest message.

    Args:
        state: The conversation so far (mutated in place).
        user_message: What the lead just said.
        llm_client: LLM client used to generate the agent's reply.

    Returns:
        The agent's reply text for this turn.

    Raises:
        ValueError: if the conversation has already ended. Callers
            should check `state.stage != ConversationStage.ENDED`
            before calling this.
    """
    if state.stage == ConversationStage.ENDED:
        raise ValueError(
            "Cannot continue a conversation that has already ended. "
            "Check state.stage before calling continue_conversation()."
        )

    state.history.append({"role": "user", "content": user_message})
    state.total_user_turns += 1
    state.user_turns_in_stage += 1

    if _mentions_any(user_message, _OPT_OUT_PHRASES):
        state.opted_out = True
        state.stage = ConversationStage.CLOSING
        state.user_turns_in_stage = 0

    _advance_stage_if_needed(state)

    raw_reply = _generate_agent_reply(state, llm_client)
    reply, ended_via_marker = _strip_end_marker(raw_reply)
    state.history.append({"role": "assistant", "content": reply})

    reached_closing_turn_cap = (
        state.stage == ConversationStage.CLOSING
        and state.user_turns_in_stage >= MAX_TURNS_IN_CLOSING
    )
    if ended_via_marker or reached_closing_turn_cap:
        state.stage = ConversationStage.ENDED

    if state.total_user_turns >= MAX_TOTAL_USER_TURNS:
        state.stage = ConversationStage.ENDED

    return reply


def _advance_stage_if_needed(state: ConversationState) -> None:
    """Deterministic stage progression based on turn counts and opt-out."""
    if state.opted_out:
        return

    if state.stage == ConversationStage.GREETING:
        state.stage = ConversationStage.QUALIFYING
        state.user_turns_in_stage = 0
    elif (
        state.stage == ConversationStage.QUALIFYING
        and state.user_turns_in_stage >= TURNS_BEFORE_ADVISING
    ):
        state.stage = ConversationStage.ADVISING
        state.user_turns_in_stage = 0
    elif (
        state.stage == ConversationStage.ADVISING
        and state.user_turns_in_stage >= TURNS_BEFORE_CLOSING
    ):
        state.stage = ConversationStage.CLOSING
        state.user_turns_in_stage = 0


def _generate_agent_reply(state: ConversationState, llm_client: LLMClient) -> str:
    system_prompt = build_system_prompt(state.lead, state.stage)
    messages = [{"role": "system", "content": system_prompt}] + state.history
    return llm_client.generate(messages)


def _mentions_any(text: str, phrases: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(phrase in lowered for phrase in phrases)


def _strip_end_marker(reply: str) -> tuple[str, bool]:
    """Remove the LLM's end-of-call marker from reply text, if present.

    Real testing showed the model sometimes includes the marker on a
    reply that still ends in a question (e.g. proposing a meeting time
    and asking "Does that work for you?" in the same breath as the
    marker) despite the prompt explicitly saying not to. A trailing
    question mark is a reliable enough signal that the agent is still
    waiting on an answer, so it overrides the marker: better to run
    one extra turn than to hang up on the lead mid-question.

    Returns:
        A (cleaned_reply, call_ended) tuple. cleaned_reply never
        contains the raw marker text, so it's always safe to show or
        speak to the lead.
    """
    if END_CALL_MARKER not in reply:
        return reply, False

    cleaned = reply.replace(END_CALL_MARKER, "").strip()
    if cleaned.endswith("?"):
        return cleaned, False
    return cleaned, True
