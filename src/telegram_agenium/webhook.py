"""Webhook handler that bridges Telegram webhooks and agent:// protocol."""

from __future__ import annotations

from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from .converter import telegram_to_agent, agent_to_telegram
from .types import ProtocolFrame, make_response


class WebhookBridge:
    """Bridges Telegram webhook updates to the agent:// handler and back."""

    def __init__(self, agent_handler=None):
        self._agent_handler = agent_handler

    def set_handler(self, handler):
        self._agent_handler = handler

    async def handle_telegram_webhook(self, request: Request) -> JSONResponse:
        """Receive a Telegram webhook, convert to agent frame, process, return."""
        body = await request.json()
        frame = telegram_to_agent(body)

        if self._agent_handler:
            from .converter import agent_message_to_dict
            message = agent_message_to_dict(frame)
            result = await self._agent_handler(message)
            resp_frame = make_response(frame.session_id, frame.message_id, result)
            reply = agent_to_telegram(resp_frame)
            return JSONResponse(reply)

        return JSONResponse({"ok": True})

    def routes(self, path: str = "/webhook/telegram") -> list[Route]:
        return [Route(path, self.handle_telegram_webhook, methods=["POST"])]
