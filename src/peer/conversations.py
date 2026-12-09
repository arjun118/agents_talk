import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_lock = threading.Lock()


def _store_path() -> Path:
    configured = Path(os.getenv("A2A_CONVERSATIONS_FILE", "data/conversations.jsonl"))
    if not configured.is_absolute():
        configured = Path(__file__).resolve().parents[2] / configured
    return configured


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append(event: dict[str, Any]) -> None:
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, path.open("a", encoding="utf-8") as output:
        output.write(json.dumps({**event, "timestamp": _timestamp()}, ensure_ascii=False) + "\n")
        output.flush()


def start_conversation(conversation_id: str, topic: str) -> None:
    _append({"event": "started", "conversation_id": conversation_id, "topic": topic})


def record_turn(
    conversation_id: str, turn: int, role: str, content: str
) -> None:
    _append(
        {
            "event": "turn",
            "conversation_id": conversation_id,
            "turn": turn,
            "role": role,
            "content": content,
        }
    )


def finish_conversation(conversation_id: str, summary: str) -> None:
    _append(
        {"event": "completed", "conversation_id": conversation_id, "summary": summary}
    )


def fail_conversation(conversation_id: str, error: str) -> None:
    _append({"event": "failed", "conversation_id": conversation_id, "error": error})


def _read_events() -> list[dict[str, Any]]:
    path = _store_path()
    if not path.exists():
        return []
    events = []
    with _lock, path.open(encoding="utf-8") as source:
        for line in source:
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                events.append(value)
    return events


def list_conversations() -> list[dict[str, Any]]:
    conversations: dict[str, dict[str, Any]] = {}
    for event in _read_events():
        conversation_id = event.get("conversation_id")
        if not conversation_id:
            continue
        item = conversations.setdefault(
            conversation_id,
            {
                "id": conversation_id,
                "topic": "",
                "status": "running",
                "updated_at": event.get("timestamp"),
                "turn_count": 0,
            },
        )
        item["updated_at"] = event.get("timestamp", item["updated_at"])
        if event.get("event") == "started":
            item["topic"] = event.get("topic", "")
        elif event.get("event") == "turn":
            item["turn_count"] += 1
        elif event.get("event") in {"completed", "failed"}:
            item["status"] = event["event"]
    return sorted(
        conversations.values(), key=lambda item: item.get("updated_at") or "", reverse=True
    )


def get_conversation(conversation_id: str) -> dict[str, Any] | None:
    conversation: dict[str, Any] | None = None
    for event in _read_events():
        if event.get("conversation_id") != conversation_id:
            continue
        if event.get("event") == "started":
            conversation = {
                "id": conversation_id,
                "topic": event.get("topic", ""),
                "status": "running",
                "turns": [],
                "summary": "",
                "error": "",
            }
        elif conversation is not None and event.get("event") == "turn":
            conversation["turns"].append(
                {"turn": event.get("turn"), "role": event.get("role"), "content": event.get("content", "")}
            )
        elif conversation is not None and event.get("event") == "completed":
            conversation["status"] = "completed"
            conversation["summary"] = event.get("summary", "")
        elif conversation is not None and event.get("event") == "failed":
            conversation["status"] = "failed"
            conversation["error"] = event.get("error", "Discussion failed")
    return conversation
