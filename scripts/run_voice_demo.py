"""Voice demo of the PlannerAI sales conversation agent.

Uses your microphone and speakers instead of typing, but the
underlying conversation logic (start_conversation/continue_conversation)
is identical to scripts/run_text_demo.py, only the input/output layer
changes. Role-plays as the first Pending lead found in leads.xlsx.

Each of your turns records for a fixed duration rather than detecting
when you stop speaking. Real silence/turn detection is what Phase 8's
LiveKit Agents integration provides; building a custom version of that
here would be throwaway work.

Requires OPENAI_API_KEY (see .env.example) and a downloaded Piper
voice model:
    python -m piper.download_voices --download-dir voice_models en_US-lessac-medium

Usage:
    python scripts/run_voice_demo.py
"""
from __future__ import annotations

import dataclasses
import json
import sys
import tempfile
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from config.logging_config import configure_logging
from src.agent.conversation import ConversationState, continue_conversation, start_conversation
from src.agent.output_parser import extract_call_result
from src.agent.stages import ConversationStage
from src.crm.excel_reader import get_pending_leads
from src.crm.excel_writer import update_lead_after_call
from src.llm.client import OpenAIClient, LLMClient
from src.voice.audio_utils import play_audio_file, record_from_microphone
from src.voice.stt_whisper import transcribe
from src.voice.tts_piper import synthesize_to_file

RECORDING_SECONDS = 6.0


def speak(text: str, tmp_dir: Path) -> None:
    """Synthesize text to speech and play it through the speaker."""
    print(f"Agent: {text}\n")
    wav_path = synthesize_to_file(text, tmp_dir / "agent_reply.wav")
    play_audio_file(wav_path)


def listen(tmp_dir: Path) -> str:
    """Record from the microphone and transcribe it to text."""
    wav_path = record_from_microphone(tmp_dir / "user_reply.wav", duration_seconds=RECORDING_SECONDS)
    text = transcribe(wav_path)
    print(f"You: {text}\n")
    return text


def run_voice_call(state: ConversationState, llm_client: LLMClient, tmp_dir: Path) -> None:
    """Drive one voice call to completion, mutating state in place."""
    speak(state.history[-1]["content"], tmp_dir)
    try:
        while state.stage != ConversationStage.ENDED:
            user_text = listen(tmp_dir)
            if not user_text:
                print("[heard nothing, try again]\n")
                continue
            reply = continue_conversation(state, user_text, llm_client)
            speak(reply, tmp_dir)
    except KeyboardInterrupt:
        print("\n[call ended early by user]")


def main() -> None:
    """Run a voice conversation against the first Pending lead."""
    configure_logging()

    pending_leads = get_pending_leads()
    if not pending_leads:
        print("No Pending leads found. Run scripts/seed_sample_data.py first.")
        return

    lead = pending_leads[0]
    print(f"Role-playing as lead: {lead.name} ({lead.phone})")
    print(f"Each of your turns records for {RECORDING_SECONDS:.0f}s. Press Ctrl+C to end early.\n")

    llm_client = OpenAIClient()
    state = start_conversation(lead, llm_client)

    with tempfile.TemporaryDirectory() as tmp:
        run_voice_call(state, llm_client, Path(tmp))

    print(f"--- Call ended. Final stage: {state.stage.value}, opted_out: {state.opted_out} ---")

    print("\nExtracting structured CRM data from the transcript...")
    result = extract_call_result(state, llm_client)
    result_dict = dataclasses.asdict(result)
    result_dict["status"] = result.status.value
    result_dict["qualification"] = result.qualification.value
    print(json.dumps(result_dict, indent=2))

    update_lead_after_call(lead, result)
    print(f"\nWrote result back to data/leads.xlsx for {lead.lead_id} ({lead.name}).")
    print(
        "Note: this lead is no longer Pending, re-run scripts/seed_sample_data.py "
        "to reset all sample leads if you want to test again."
    )


if __name__ == "__main__":
    main()
