"""Tests for Telegram ↔ agent:// message conversion."""

import pytest
from telegram_agenium.converter import telegram_to_agent, agent_to_telegram, agent_message_to_dict
from telegram_agenium.types import ProtocolFrame, MessageType, make_response, make_error


SAMPLE_UPDATE = {
    "update_id": 123,
    "message": {
        "message_id": 456,
        "from": {"id": 789, "username": "testuser", "first_name": "Test"},
        "chat": {"id": -100123, "type": "group"},
        "text": "Hello agent!",
    },
}


def test_telegram_to_agent_basic():
    frame = telegram_to_agent(SAMPLE_UPDATE)
    assert frame.type == MessageType.REQUEST
    assert frame.payload["method"] == "message"
    assert frame.payload["params"]["content"] == "Hello agent!"
    assert frame.payload["params"]["sender"]["username"] == "testuser"
    assert frame.payload["params"]["chat"]["id"] == -100123


def test_telegram_to_agent_with_session():
    frame = telegram_to_agent(SAMPLE_UPDATE, session_id="my-session")
    assert frame.session_id == "my-session"


def test_telegram_to_agent_empty_message():
    frame = telegram_to_agent({"message": {}})
    assert frame.payload["params"]["content"] == ""


def test_agent_to_telegram_response():
    frame = make_response("s1", "r1", {"response": "Here is the answer"})
    result = agent_to_telegram(frame)
    assert result["text"] == "Here is the answer"


def test_agent_to_telegram_string_result():
    frame = make_response("s1", "r1", "plain text result")
    result = agent_to_telegram(frame)
    assert result["text"] == "plain text result"


def test_agent_to_telegram_error():
    frame = make_error("s1", "NOT_FOUND", "Agent not found")
    result = agent_to_telegram(frame)
    assert "NOT_FOUND" in result["text"]
    assert "Agent not found" in result["text"]


def test_agent_message_to_dict():
    frame = telegram_to_agent(SAMPLE_UPDATE, session_id="sess1")
    msg = agent_message_to_dict(frame)
    assert msg["content"] == "Hello agent!"
    assert msg["method"] == "message"
    assert msg["session_id"] == "sess1"


def test_roundtrip():
    """Telegram update → agent frame → simplified message → response → telegram reply."""
    frame = telegram_to_agent(SAMPLE_UPDATE)
    msg = agent_message_to_dict(frame)
    assert msg["content"] == "Hello agent!"

    resp = make_response(frame.session_id, frame.message_id, {"response": f"Echo: {msg['content']}"})
    reply = agent_to_telegram(resp)
    assert reply["text"] == "Echo: Hello agent!"
