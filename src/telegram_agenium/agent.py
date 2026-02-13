"""Bot-as-Agent server — serves agent:// protocol over HTTP."""

from __future__ import annotations

from typing import Any, Callable, Awaitable

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from .types import AgentCard, ProtocolFrame, make_response, make_error
from .converter import agent_message_to_dict


AgentHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class AgentServer:
    """HTTP server that exposes the bot as an agent:// endpoint."""

    def __init__(self, agent_name: str, agent_domain: str, description: str = ""):
        self.agent_name = agent_name
        self.agent_domain = agent_domain
        self._handler: AgentHandler | None = None
        self.card = AgentCard(
            name=agent_name,
            domain=agent_domain,
            description=description,
        )
        self.app = Starlette(routes=[
            Route("/.well-known/agent.json", self._serve_card, methods=["GET"]),
            Route("/agent/message", self._handle_message, methods=["POST"]),
            Route("/health", self._health, methods=["GET"]),
        ])

    def set_handler(self, handler: AgentHandler):
        self._handler = handler

    async def _serve_card(self, request: Request) -> JSONResponse:
        return JSONResponse(self.card.to_dict())

    async def _handle_message(self, request: Request) -> JSONResponse:
        try:
            body = await request.json()
            frame = ProtocolFrame.from_dict(body)
            message = agent_message_to_dict(frame)

            if self._handler is None:
                err = make_error(frame.session_id, "NO_HANDLER", "No agent handler registered", frame.message_id)
                return JSONResponse(err.to_dict(), status_code=501)

            result = await self._handler(message)
            resp = make_response(frame.session_id, frame.message_id, result)
            return JSONResponse(resp.to_dict())

        except Exception as e:
            err = make_error("unknown", "INTERNAL_ERROR", str(e))
            return JSONResponse(err.to_dict(), status_code=500)

    async def _health(self, request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok", "agent": f"{self.agent_name}.{self.agent_domain}"})
