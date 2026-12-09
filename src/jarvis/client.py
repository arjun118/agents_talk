import os

from peer.client import PeerReply, send_message

ULTRON_URL = os.getenv("ULTRON_URL", "http://127.0.0.1:8002/")


async def ask_ultron(message: str, context_id: str | None = None) -> PeerReply:
    """Jarvis's outbound A2A client capability."""
    return await send_message(ULTRON_URL, message, context_id=context_id)
