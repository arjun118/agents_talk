import os

from peer.client import PeerReply, send_message

JARVIS_URL = os.getenv("JARVIS_URL", "http://127.0.0.1:8001/")


async def ask_jarvis(message: str, context_id: str | None = None) -> PeerReply:
    """Ultron's outbound A2A client capability for future peer-initiated work."""
    return await send_message(JARVIS_URL, message, context_id=context_id)
