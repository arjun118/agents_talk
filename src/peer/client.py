import httpx
from dataclasses import dataclass
import os

from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_message_text, get_stream_response_text, new_text_message
from a2a.types import Role, SendMessageRequest


@dataclass(frozen=True)
class PeerReply:
    text: str
    context_id: str | None = None
    task_id: str | None = None


async def send_message(
    agent_url: str, text: str, *, context_id: str | None = None
) -> PeerReply:
    """Discover a peer from its Agent Card and send one A2A message."""
    timeout = float(os.getenv("A2A_HTTP_TIMEOUT_SECONDS", "300"))
    async with httpx.AsyncClient(timeout=timeout) as http_client:
        resolver = A2ACardResolver(httpx_client=http_client, base_url=agent_url)
        card = await resolver.get_agent_card()
        client = await create_client(
            agent=card,
            client_config=ClientConfig(httpx_client=http_client, streaming=False),
        )
        request = SendMessageRequest(
            message=new_text_message(
                text, role=Role.ROLE_USER, context_id=context_id
            )
        )
        reply = PeerReply(text="")
        async for event in client.send_message(request):
            reply = _extract_reply(event)
        await client.close()
        return reply


def _extract_reply(event) -> PeerReply:
    if event.HasField("task"):
        return PeerReply(
            text="\n".join(
                part.text
                for artifact in event.task.artifacts
                for part in artifact.parts
                if part.HasField("text")
            ),
            context_id=event.task.context_id,
            task_id=event.task.id,
        )
    if event.HasField("message"):
        return PeerReply(
            text=get_message_text(event.message),
            context_id=event.message.context_id or None,
            task_id=event.message.task_id or None,
        )
    if event.HasField("artifact_update"):
        return PeerReply(
            text="\n".join(
                part.text
                for part in event.artifact_update.artifact.parts
                if part.HasField("text")
            ),
            context_id=event.artifact_update.context_id,
            task_id=event.artifact_update.task_id,
        )
    return PeerReply(text=get_stream_response_text(event))
