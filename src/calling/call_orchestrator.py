"""Loop over Pending leads and dispatch a simulated call for each one.

Requires the LiveKit worker (scripts/run_livekit_worker.py) to already
be running in another terminal, waiting for jobs. For each Pending
lead this module: creates a room, explicitly dispatches the worker to
it with that lead's ID, and prints a browser URL for a human to join
and role-play the lead. It then waits for the worker to finish (it
writes the result back to Excel itself, Phase 6) before moving on.

This is the "simulated calling" workflow: no real phone numbers are
dialed (no Twilio account, per earlier project decision). Each lead
still needs a human to join and talk, same limitation as the Phase 4
and Phase 7 demos, just now over LiveKit's real-time transport instead
of typed text or a fixed-duration recording.
"""
from __future__ import annotations

import asyncio
import json
import logging

from livekit import api

from src.calling.token_utils import DEV_API_KEY, DEV_API_SECRET, DEV_SERVER_URL, generate_participant_token
from src.crm.excel_reader import get_pending_leads, load_all_leads
from src.crm.models import CallStatus, Lead

logger = logging.getLogger(__name__)

LIVEKIT_HTTP_URL = "http://localhost:7880"
AGENT_NAME = "plannerai-agent"
WEB_CLIENT_BASE_URL = "http://localhost:8000/index.html"
POLL_INTERVAL_SECONDS = 2.0
CALL_TIMEOUT_SECONDS = 900  # 15 minutes, generous ceiling for one call


def room_name_for_lead(lead: Lead) -> str:
    """Deterministic room name for a lead, so re-running is idempotent."""
    return f"call-{lead.lead_id}"


async def dispatch_call(lkapi: api.LiveKitAPI, lead: Lead) -> str:
    """Create a room and explicitly dispatch the agent worker to it for one lead.

    Returns:
        The browser URL for a human to join and role-play this lead.
    """
    room = room_name_for_lead(lead)

    await lkapi.room.create_room(api.CreateRoomRequest(name=room))
    await lkapi.agent_dispatch.create_dispatch(
        api.CreateAgentDispatchRequest(
            agent_name=AGENT_NAME,
            room=room,
            metadata=json.dumps({"lead_id": lead.lead_id}),
        )
    )

    token = generate_participant_token(room, identity=f"lead-{lead.lead_id}", display_name=lead.name)
    return f"{WEB_CLIENT_BASE_URL}?room={room}&token={token}&server={DEV_SERVER_URL}"


async def wait_for_call_completion(lead: Lead, timeout_seconds: float = CALL_TIMEOUT_SECONDS) -> bool:
    """Poll the Excel CRM until this lead's Status is no longer Pending.

    The worker writes the result back via excel_writer.py (Phase 6)
    when the call ends; polling the CRM avoids needing a separate
    IPC/signaling mechanism between the orchestrator and worker
    processes, Excel is already the single source of truth.

    Returns:
        True if the call completed within the timeout, False otherwise.
    """
    elapsed = 0.0
    while elapsed < timeout_seconds:
        current = next((l for l in load_all_leads() if l.lead_id == lead.lead_id), None)
        if current is not None and current.status != CallStatus.PENDING:
            return True
        await asyncio.sleep(POLL_INTERVAL_SECONDS)
        elapsed += POLL_INTERVAL_SECONDS
    return False


async def run_all_pending_calls() -> None:
    """Dispatch a simulated call for every Pending lead, one at a time."""
    pending_leads = get_pending_leads()
    if not pending_leads:
        print("No Pending leads found. Run scripts/seed_sample_data.py first.")
        return

    async with api.LiveKitAPI(
        url=LIVEKIT_HTTP_URL, api_key=DEV_API_KEY, api_secret=DEV_API_SECRET
    ) as lkapi:
        for index, lead in enumerate(pending_leads, start=1):
            print(f"\n=== Call {index}/{len(pending_leads)}: {lead.name} ({lead.lead_id}) ===")
            join_url = await dispatch_call(lkapi, lead)
            print(f"Open this URL in your browser to role-play as {lead.name}:")
            print(f"  {join_url}")
            print(
                "This terminal does not take input, everything happens in the browser tab. "
                "The page shows 'Call ended' once Aanya hangs up; come back here for the next URL."
            )
            print("Waiting for the call to finish...")

            completed = await wait_for_call_completion(lead)
            if completed:
                print(f"Call with {lead.name} finished, result written to data/leads.xlsx.")
            else:
                print(
                    f"Timed out waiting for the call with {lead.name} to finish "
                    f"after {CALL_TIMEOUT_SECONDS:.0f}s. Moving on to the next lead."
                )

    print("\nAll Pending leads processed.")
