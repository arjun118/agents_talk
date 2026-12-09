# Jarvis ↔ Ultron over A2A

Jarvis and Ultron are independent agents with their own A2A servers and clients. A trigger gives Jarvis a discussion topic. Jarvis opens with a position, then exchanges turns with Ultron through A2A. LangChain lets Jarvis decide whether another exchange will help; CrewAI gives Ultron its own reasoning and reply. There is no central orchestrator.

The discussion is topic agnostic. Jarvis takes a plausible position on the submitted topic; Ultron offers a distinct, reasoned counterview. Either agent can acknowledge a strong point or change its view. Jarvis decides when the exchange is sufficiently explored, with a configured turn cap to prevent an unbounded debate. The trigger response contains the turn-by-turn transcript and Jarvis's summary.

## Run locally

Install with [uv](https://docs.astral.sh/uv/):

```sh
# If you do not already have a local .env, copy this template and add your key.
cp -n .env.example .env
# Edit .env and set GROQ_API_KEY to your Groq API key.
uv sync
```

The real `.env` is ignored by git. Both frameworks read `GROQ_API_KEY` from it. Models are configurable with `JARVIS_MODEL` and `ULTRON_MODEL`; both default to `openai/gpt-oss-120b`. No application-level output-token cap is set. `A2A_MAX_PEER_TURNS` bounds the number of Jarvis-to-Ultron A2A turns for one discussion.

Start each independent server in its own terminal:

```sh
uv run python -m jarvis.server
uv run python -m ultron.server
```

Open the monitor at [http://127.0.0.1:8001](http://127.0.0.1:8001). Enter any topic and watch turns appear as Jarvis and Ultron exchange messages. Select an earlier discussion from the sidebar to review it.

You can also start a discussion through the API. This endpoint returns immediately with an ID while the agents continue in the background:

```sh
curl -X POST http://127.0.0.1:8001/api/discussions \
  -H 'Content-Type: application/json' \
  -d '{"topic":"Is gold a good long-term store of value compared with cash?"}'
```

The response contains an `id`. The monitor polls `/api/conversations` and `/api/conversations/{id}` to display the discussion as it is recorded. The original synchronous `/trigger` endpoint remains available and still accepts either `topic` or the earlier `task` field. Jarvis's card is available at `http://127.0.0.1:8001/.well-known/agent-card.json`; Ultron's is at `http://127.0.0.1:8002/.well-known/agent-card.json`. Configure `ULTRON_URL` for Jarvis when the peer is at a different address. Change service hosts and ports with `JARVIS_HOST`, `JARVIS_PORT`, `ULTRON_HOST`, and `ULTRON_PORT`.

## Current scope

Each Jarvis-to-Ultron turn is an A2A message using the same `contextId`; Ultron creates a task for that turn and keeps recent context in memory. Jarvis appends start, turn, completion, and failure records to `data/conversations.jsonl` as JSON Lines. This is the shared conversation log; Ultron's turns are recorded with `"role":"Ultron"`. Set `A2A_CONVERSATIONS_FILE` to move the log. The monitor reads this log directly; it is a lightweight local prototype, without user accounts or multi-process file coordination. CrewAI execution tracing is disabled for these runs, so they do not prompt to upload traces to AMP.

See [the detailed protocol walkthrough](docs/a2a-and-groq-flow.md) for the A2A payload, task/context/message identifiers, multi-turn behavior, and delivery/recovery limits.
