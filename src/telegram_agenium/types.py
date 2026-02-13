"""Agenium protocol types for Telegram integration."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


PROTOCOL_VERSION = "1.0"


class MessageType(str, Enum):
    REQUEST = "REQUEST"
    RESPONSE = "RESPONSE"
    EVENT = "EVENT"
    ERROR = "ERROR"


def generate_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass
class ProtocolFrame:
    version: str = PROTOCOL_VERSION
    message_id: str = field(default_factory=generate_id)
    type: MessageType = MessageType.REQUEST
    session_id: str = field(default_factory=generate_id)
    timestamp: float = field(default_factory=time.time)
    reply_to: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = {
            "version": self.version,
            "messageId": self.message_id,
            "type": self.type.value,
            "sessionId": self.session_id,
            "timestamp": self.timestamp,
            "payload": self.payload,
        }
        if self.reply_to:
            d["replyTo"] = self.reply_to
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ProtocolFrame:
        return cls(
            version=data.get("version", PROTOCOL_VERSION),
            message_id=data.get("messageId", generate_id()),
            type=MessageType(data.get("type", "REQUEST")),
            session_id=data.get("sessionId", generate_id()),
            timestamp=data.get("timestamp", time.time()),
            reply_to=data.get("replyTo"),
            payload=data.get("payload", {}),
        )


def make_request(session_id: str, method: str, params: dict | None = None) -> ProtocolFrame:
    return ProtocolFrame(
        type=MessageType.REQUEST,
        session_id=session_id,
        payload={"method": method, "params": params or {}},
    )


def make_response(session_id: str, reply_to: str, result: Any) -> ProtocolFrame:
    return ProtocolFrame(
        type=MessageType.RESPONSE,
        session_id=session_id,
        reply_to=reply_to,
        payload={"success": True, "result": result},
    )


def make_error(session_id: str, code: str, message: str, reply_to: str | None = None) -> ProtocolFrame:
    return ProtocolFrame(
        type=MessageType.ERROR,
        session_id=session_id,
        reply_to=reply_to,
        payload={"code": code, "message": message},
    )


@dataclass
class AgentCard:
    """Agent card served at /.well-known/agent.json"""
    name: str
    domain: str
    description: str = ""
    version: str = "0.1.0"
    capabilities: list[str] = field(default_factory=lambda: ["messaging"])
    endpoint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "agentId": f"{self.name}.{self.domain}",
            "name": self.name,
            "domain": self.domain,
            "description": self.description,
            "version": self.version,
            "capabilities": self.capabilities,
            "endpoint": self.endpoint,
            "protocol": "agent://",
        }
