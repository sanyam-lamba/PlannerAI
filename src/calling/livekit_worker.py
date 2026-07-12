"""LiveKit Agents worker: joins a call room and drives one lead's conversation.

Run as a persistent process (left running in its own terminal):
    python scripts/run_livekit_worker.py dev

It registers with the local LiveKit server and waits for jobs. Each
job is one call for one lead, explicitly dispatched by
call_orchestrator.py with the lead's ID in the job metadata.

Nothing about the conversation itself lives here. start_conversation()
and continue_conversation() (Phase 4) do all the actual work; this
file only wires LiveKit's real-time room/audio/turn-detection to them
via the adapters in livekit_adapters.py.
"""
from __future__ import annotations

import asyncio
import json

from livekit.agents import Agent, AgentSession, JobContext, WorkerOptions, cli

from config.logging_config import configure_logging
from src.agent.conversation import start_conversation
from src.agent.output_parser import extract_call_result
from src.agent.stages import ConversationStage
from src.calling.livekit_adapters import ConversationLLM, PiperTTS, WhisperSTT
from src.crm.excel_reader import load_all_leads
from src.crm.excel_writer import update_lead_after_call
from src.crm.models import Lead
from src.llm.client import OpenAIClient

AGENT_NAME = "plannerai-agent"
STAGE_POLL_INTERVAL_SECONDS = 0.5


def _find_lead_by_id(lead_id: str) -> Lead:
    """Look up a lead by ID from the Excel CRM.

    Raises:
        ValueError: if no lead with that ID exists.
    """
    for lead in load_all_leads():
        if lead.lead_id == lead_id:
            return lead
    raise ValueError(f"Lead ID '{lead_id}' not found in the CRM.")


async def entrypoint(ctx: JobContext) -> None:
    """Handle one dispatched call end to end: converse, then extract and write results."""
    await ctx.connect()

    metadata = json.loads(ctx.job.metadata) if ctx.job.metadata else {}
    lead_id = metadata.get("lead_id")
    if not lead_id:
        raise ValueError(
            "Job metadata is missing 'lead_id'. This job should only ever be "
            "dispatched by call_orchestrator.py."
        )

    lead = _find_lead_by_id(lead_id)
    llm_client = OpenAIClient()

    # Phase 4's greeting is generated once, up front, then spoken directly
    # via session.say() below, rather than through the LLM adapter, so
    # turn 0 doesn't need a fabricated "user" message to trigger a
    # chat() call just to produce the opening line.
    conversation_state = start_conversation(lead, llm_client)
    greeting_text = conversation_state.history[-1]["content"]

    session = AgentSession(
        stt=WhisperSTT(),
        tts=PiperTTS(),
        llm=ConversationLLM(conversation_state, llm_client),
        # "vad" uses the bundled local Silero VAD for end-of-speech
        # detection. The default tries LiveKit's cloud semantic turn
        # detector first, which requires real LiveKit Cloud credentials
        # (not the local devkey/secret) and stalls trying to reach it.
        # Our own conversation.py already owns turn/stage logic, plain
        # VAD end-pointing is all that's needed here.
        turn_detection="vad",
        # Real testing on laptop speakers (no headphones) showed Aanya's
        # own voice leaking back through the mic as echo, confirmed by
        # feeding an attenuated copy of her own audio back through
        # Whisper and getting her exact sentence back as a "user"
        # transcript. The framework's default (0.5s, 0 words) treats
        # any half-second of sound as a real interruption, which an
        # echo trivially satisfies, cutting her off mid-sentence.
        # Raising both thresholds means a stray echo blip is no longer
        # enough; a real interruption still gets through fine. This is
        # a mitigation, not a fix, headphones remove the echo path
        # entirely and are the actual solution.
        min_interruption_duration=1.2,
        min_interruption_words=2,
    )

    agent = Agent(instructions="You are Aanya, an AI wedding concierge for PlannerAI.")

    # If the lead hangs up mid-call, LiveKit closes the session on its
    # own (confirmed during testing: "closing agent session due to
    # participant disconnect"). Nothing would otherwise tell the polling
    # loop below to stop, it would hang forever waiting for a stage
    # that will never arrive. This event lets an unexpected disconnect
    # end the call the same way a normal goodbye does, so whatever was
    # captured still gets extracted and written to the CRM.
    session_closed = asyncio.Event()
    session.on("close", lambda _ev: session_closed.set())

    await session.start(agent=agent, room=ctx.room)
    # Awaiting the handle matters: it only resolves once the greeting has
    # actually been received by a participant, not just synthesized. In
    # an empty room (no one has joined yet) this waits indefinitely,
    # which is correct, there's no one to greet yet.
    await session.say(greeting_text)

    while conversation_state.stage != ConversationStage.ENDED and not session_closed.is_set():
        await asyncio.sleep(STAGE_POLL_INTERVAL_SECONDS)

    result = extract_call_result(conversation_state, llm_client)
    update_lead_after_call(lead, result)

    if not session_closed.is_set():
        await session.aclose()
    ctx.shutdown(reason="call complete")


def main() -> None:
    """Run the LiveKit Agents worker (registers with the local server, waits for jobs)."""
    configure_logging()
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, agent_name=AGENT_NAME))


if __name__ == "__main__":
    main()
