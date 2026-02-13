"""Convert between Telegram messages and agent:// protocol frames."""

from __future__ import annotations

from typing import Any

from .types import ProtocolFrame, MessageType, make_request, make_response, generate_id


def telegram_to_agent(update_data: dict[str, Any], session_id: str | None = None) -> ProtocolFrame:
    """Convert a Telegram Update dict to an agent:// request frame."""
    sid = session_id or generate_id()
    message = update_data.get("message", {})
    
    text = message.get("text", "")
    user = message.get("from", {})
    chat = message.get("chat", {})

    params: dict[str, Any] = {
        "content": text,
        "sender": {
            "id": user.get("id"),
            "username": user.get("username"),
            "first_name": user.get("first_name"),
        },
        "chat": {
            "id": chat.get("id"),
            "type": chat.get("type"),
        },
        "telegram_message_id": message.get("message_id"),
    }

    return make_request(sid, method="message", params=params)


def agent_to_telegram(frame: ProtocolFrame) -> dict[str, Any]:
    """Convert an agent:// response frame to Telegram-compatible reply data."""
    payload = frame.payload

    if frame.type == MessageType.RESPONSE:
        result = payload.get("result", "")
        if isinstance(result, dict):
            text = result.get("response") or result.get("text") or result.get("content") or str(result)
        else:
            text = str(result)
    elif frame.type == MessageType.ERROR:
        text = f"⚠️ Error [{payload.get('code', 'UNKNOWN')}]: {payload.get('message', 'Unknown error')}"
    else:
        text = str(payload)

    return {"text": text}


def agent_message_to_dict(frame: ProtocolFrame) -> dict[str, Any]:
    """Extract a simplified message dict from an incoming agent request frame."""
    params = frame.payload.get("params", {})
    return {
        "content": params.get("content", ""),
        "method": frame.payload.get("method", "message"),
        "sender": params.get("sender", {}),
        "session_id": frame.session_id,
        "message_id": frame.message_id,
    }
