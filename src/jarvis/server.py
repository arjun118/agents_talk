import asyncio
import os
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.routing import Route

from peer.server import build_app, serve
from peer.conversations import get_conversation, list_conversations, start_conversation
from jarvis.brain import discuss, respond

HOST = os.getenv("JARVIS_HOST", "127.0.0.1")
PORT = int(os.getenv("JARVIS_PORT", "8001"))
URL = os.getenv("JARVIS_URL", f"http://{HOST}:{PORT}/")
INDEX_HTML = Path(__file__).parent / "static" / "index.html"
_background_runs: set[asyncio.Task] = set()


class DiscussionRequest(BaseModel):
    topic: str


async def run_discussion(topic: str, conversation_id: str) -> None:
    try:
        await discuss(topic, conversation_id=conversation_id, already_started=True)
    except Exception:
        # The discussion record stores its failure; keep the background task observed.
        pass


async def trigger(request: Request) -> JSONResponse:
    try:
        payload = await request.json()
    except (ValueError, UnicodeDecodeError):
        return JSONResponse(
            {"error": "Expected a JSON object with a 'topic' string."}, status_code=400
        )
    topic = payload.get("topic", payload.get("task")) if isinstance(payload, dict) else None
    if not isinstance(topic, str) or not topic.strip():
        return JSONResponse({"error": "Expected a non-empty 'topic' string."}, status_code=400)
    return JSONResponse({"response": await respond(topic)})


app = build_app(
    name="Jarvis",
    description="Jarvis: an independent conversational agent reachable over A2A.",
    url=URL,
    skill_id="jarvis-discussion",
    skill_description="Discusses a topic with Ultron through multiple A2A turns.",
    brain=respond,
    extra_routes=[Route("/trigger", trigger, methods=["POST"])],
)


@app.get("/", include_in_schema=False)
async def monitor() -> FileResponse:
    return FileResponse(INDEX_HTML)


@app.post("/api/discussions", status_code=202)
async def start_discussion(payload: DiscussionRequest) -> dict[str, str]:
    topic = payload.topic.strip()
    if not topic:
        raise HTTPException(status_code=400, detail="Topic cannot be empty.")
    conversation_id = str(uuid4())
    start_conversation(conversation_id, topic)
    task = asyncio.create_task(run_discussion(topic, conversation_id))
    _background_runs.add(task)
    task.add_done_callback(_background_runs.discard)
    return {"id": conversation_id, "status": "running"}


@app.get("/api/conversations")
async def conversations() -> list[dict]:
    return list_conversations()


@app.get("/api/conversations/{conversation_id}")
async def conversation(conversation_id: str) -> dict:
    result = get_conversation(conversation_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return result


if __name__ == "__main__":
    serve(app, HOST, PORT)
