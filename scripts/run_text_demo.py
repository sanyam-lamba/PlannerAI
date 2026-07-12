"""Text-based demo of the PlannerAI sales conversation agent.

Lets you type as the lead and see the agent's replies in the terminal,
so conversation quality can be reviewed before voice (Phase 7) is
added. Role-plays as the first Pending lead found in leads.xlsx.

Requires OPENAI_API_KEY to be set (see .env.example).

Usage:
    python scripts/run_text_demo.py
"""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from config.logging_config import configure_logging
from src.agent.conversation import continue_conversation, start_conversation
from src.agent.output_parser import extract_call_result
from src.agent.stages import ConversationStage
from src.crm.excel_reader import get_pending_leads
from src.crm.excel_writer import update_lead_after_call
from src.llm.client import OpenAIClient


def main() -> None:
    """Run an interactive text conversation against the first Pending lead."""
    configure_logging()

    pending_leads = get_pending_leads()
    if not pending_leads:
        print("No Pending leads found. Run scripts/seed_sample_data.py first.")
        return

    lead = pending_leads[0]
    print(f"Role-playing as lead: {lead.name} ({lead.phone})")
    print("Type your replies. Type 'quit' to end early.\n")

    llm_client = OpenAIClient()
    state = start_conversation(lead, llm_client)
    print(f"Agent: {state.history[-1]['content']}\n")

    while state.stage != ConversationStage.ENDED:
        user_input = input("You: ").strip()
        if user_input.lower() == "quit":
            break

        reply = continue_conversation(state, user_input, llm_client)
        print(f"\nAgent: {reply}\n")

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
