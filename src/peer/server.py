from collections.abc import Awaitable, Callable

import uvicorn
from fastapi import FastAPI
from a2a.helpers import (
    get_message_text,
    new_task_from_user_message,
    new_text_artifact_update_event,
    new_text_status_update_event,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill, TaskState

Brain = Callable[[str, str], Awaitable[str]]


class PeerExecutor(AgentExecutor):
    """A2A-to-agent adapter. Replace the supplied brain without changing A2A."""

    def __init__(self, brain: Brain) -> None:
        self._brain = brain

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        incoming = get_message_text(context.message) if context.message else ""
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_WORKING,
                text="Processing request",
            )
        )
        try:
            response = await self._brain(incoming, task.context_id)
        except Exception:
            await event_queue.enqueue_event(
                new_text_status_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    state=TaskState.TASK_STATE_FAILED,
                    text="Agent failed while processing this task",
                )
            )
            raise
        await event_queue.enqueue_event(
            new_text_artifact_update_event(
                task_id=task.id,
                context_id=task.context_id,
                name="response",
                text=response,
            )
        )
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_COMPLETED,
                text="Request completed",
            )
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("This peer does not support task cancellation yet.")


def build_app(
    *, name: str, description: str, url: str, skill_id: str, skill_description: str,
    brain: Brain,
    extra_routes: list | None = None,
) -> FastAPI:
    skill = AgentSkill(
        id=skill_id,
        name=f"{name} conversation",
        description=skill_description,
        tags=["conversation"],
        examples=["Discuss an idea with this agent."],
        input_modes=["text/plain"],
        output_modes=["text/plain"],
    )
    card = AgentCard(
        name=name,
        description=description,
        version="0.1.0",
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", protocol_version="1.0", url=url)
        ],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        skills=[skill],
    )
    handler = DefaultRequestHandler(
        agent_executor=PeerExecutor(brain),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )
    app = FastAPI()
    app.router.routes.extend(
        [
            *(extra_routes or []),
            *create_agent_card_routes(card),
            *create_jsonrpc_routes(handler, rpc_url="/"),
        ]
    )
    return app


def serve(app: FastAPI, host: str, port: int) -> None:
    uvicorn.run(app, host=host, port=port)
