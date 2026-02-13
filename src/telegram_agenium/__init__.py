"""telegram-agenium: Turn any Telegram bot into an agent:// endpoint."""

from .bot import AgeniumBot
from .agent import AgentServer
from .caller import AgentCaller
from .converter import telegram_to_agent, agent_to_telegram
from .types import ProtocolFrame, MessageType, AgentCard
from .webhook import WebhookBridge

__version__ = "0.1.0"
__all__ = [
    "AgeniumBot",
    "AgentServer",
    "AgentCaller",
    "WebhookBridge",
    "telegram_to_agent",
    "agent_to_telegram",
    "ProtocolFrame",
    "MessageType",
    "AgentCard",
]
