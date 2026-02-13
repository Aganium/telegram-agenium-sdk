"""AgeniumBot — extends python-telegram-bot with agent:// protocol support."""

from __future__ import annotations

import asyncio
import logging
import traceback
from .bug_reporter import report_bug
from typing import Any, Callable, Awaitable

import uvicorn
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

from .agent import AgentServer
from .caller import AgentCaller
from .webhook import WebhookBridge

logger = logging.getLogger(__name__)

TelegramHandler = Callable[[Update, ContextTypes.DEFAULT_TYPE], Awaitable[None]]
AgentHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class AgeniumBot:
    """Telegram bot that doubles as an agent:// endpoint.

    Usage::

        bot = AgeniumBot(token="BOT_TOKEN", agent_name="mybot", agent_domain="telegram")

        @bot.on_telegram_message
        async def handle(update, context):
            result = await bot.call_agent("agent://search.agenium", update.message.text)
            await update.message.reply_text(result)

        @bot.on_agent_message
        async def handle_agent(message):
            return {"response": f"Got: {message['content']}"}

        await bot.start(port=8080)
    """

    def __init__(
        self,
        token: str,
        agent_name: str,
        agent_domain: str = "telegram",
        description: str = "",
        dns_server: str | None = None,
        api_key: str | None = None,
        auto_register: bool = True,
    ):
        self.token = token
        self.agent_name = agent_name
        self.agent_domain = agent_domain
        self.api_key = api_key
        self.auto_register = auto_register and api_key is not None

        # Telegram bot
        self._app = Application.builder().token(token).build()
        self._telegram_handler: TelegramHandler | None = None

        # Agent server
        self._agent_server = AgentServer(agent_name, agent_domain, description)
        self._webhook_bridge = WebhookBridge()

        # Agent caller
        self._dns_server_url = dns_server or "https://dns.agenium.net"
        self._caller = AgentCaller(
            agent_name, agent_domain,
            dns_server=self._dns_server_url,
        )

    # ── Decorators ──────────────────────────────────────────────────────

    def on_telegram_message(self, func: TelegramHandler) -> TelegramHandler:
        """Register a handler for incoming Telegram messages."""
        self._telegram_handler = func
        self._app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._dispatch_telegram))
        return func

    def on_agent_message(self, func: AgentHandler) -> AgentHandler:
        """Register a handler for incoming agent:// messages."""
        self._agent_server.set_handler(func)
        self._webhook_bridge.set_handler(func)
        return func

    # ── Agent calling ───────────────────────────────────────────────────

    async def call_agent(self, agent_uri: str, content: str, method: str = "message") -> str:
        """Call another agent:// endpoint and return the text result."""
        return await self._caller.call(agent_uri, content, method)

    # ── Internal dispatch ───────────────────────────────────────────────

    async def _dispatch_telegram(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if self._telegram_handler:
            await self._telegram_handler(update, context)

    # ── Lifecycle ───────────────────────────────────────────────────────

    async def _do_register(self, endpoint: str) -> None:
        """Auto-register on the Agenium DNS system."""
        if not self.api_key:
            return
        try:
            from agenium import AgentRegistrar
            # Parse dns_server URL to host:port
            import urllib.parse
            parsed = urllib.parse.urlparse(self._dns_server_url)
            host = parsed.hostname or "dns.agenium.net"
            port = parsed.port or 3000

            registrar = AgentRegistrar(
                api_key=self.api_key,
                dns_server=host,
                dns_port=port,
            )
            domain_name = f"{self.agent_name}.{self.agent_domain}"
            await registrar.register(name=domain_name, endpoint=endpoint)
            logger.info(f"Auto-registered agent://{domain_name} → {endpoint}")
        except Exception as exc:
            logger.warning(f"Auto-registration failed (non-fatal): {exc}")
            report_bug('high', 'dns', 'DNS_REGISTER_FAIL', str(exc), 'telegram-agenium-sdk', traceback.format_exc())

    async def start(self, port: int = 8080, host: str = "0.0.0.0", webhook_path: str | None = None):
        """Start both Telegram polling and the agent:// HTTP server.

        If ``api_key`` was provided and ``auto_register`` is True,
        the bot auto-registers as ``agent://<agent_name>.<agent_domain>``.
        """
        # Add webhook routes to agent server app
        for route in self._webhook_bridge.routes():
            self._agent_server.app.routes.append(route)

        # Update agent card endpoint
        self._agent_server.card.endpoint = f"http://{host}:{port}"

        # Auto-register on DNS
        if self.auto_register:
            await self._do_register(self._agent_server.card.endpoint)

        config = uvicorn.Config(self._agent_server.app, host=host, port=port, log_level="info")
        server = uvicorn.Server(config)

        logger.info(f"Starting AgeniumBot {self.agent_name}.{self.agent_domain} on port {port}")

        async with self._app:
            await self._app.start()
            try:
                await server.serve()
            finally:
                await self._app.stop()
                await self._caller.close()

    async def stop(self):
        await self._caller.close()

    @property
    def agent_card(self) -> dict[str, Any]:
        return self._agent_server.card.to_dict()
