"""LiveKit access token generation for local dev use.

Uses the well-known local dev server credentials ("devkey"/"secret")
that `livekit-server --dev` generates automatically when no real keys
are configured. These are for local testing only, never valid against
a real deployed LiveKit server.
"""
from __future__ import annotations

from livekit import api

DEV_API_KEY = "devkey"
DEV_API_SECRET = "secret"
DEV_SERVER_URL = "ws://localhost:7880"


def generate_participant_token(room_name: str, identity: str, display_name: str) -> str:
    """Generate a LiveKit access token for a human participant to join a room.

    Args:
        room_name: Room to grant access to.
        identity: Unique participant identity within the room.
        display_name: Human-readable name shown to other participants.

    Returns:
        A signed JWT access token.
    """
    return (
        api.AccessToken(DEV_API_KEY, DEV_API_SECRET)
        .with_identity(identity)
        .with_name(display_name)
        .with_grants(api.VideoGrants(room_join=True, room=room_name))
        .to_jwt()
    )
