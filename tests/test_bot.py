"""Tests for AgentServer (the HTTP agent endpoint part of the bot)."""

import pytest
from starlette.testclient import TestClient
from telegram_agenium.agent import AgentServer
from telegram_agenium.types import make_request


@pytest.fixture
def server():
    s = AgentServer("testbot", "telegram", description="A test bot")
    return s


@pytest.fixture
def client(server):
    return TestClient(server.app)


def test_agent_card(client):
    resp = client.get("/.well-known/agent.json")
    assert resp.status_code == 200
    data = resp.json()
    assert data["agentId"] == "testbot.telegram"
    assert data["name"] == "testbot"
    assert data["protocol"] == "agent://"


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_message_no_handler(client):
    frame = make_request("s1", "message", {"content": "hello"})
    resp = client.post("/agent/message", json=frame.to_dict())
    assert resp.status_code == 501


def test_message_with_handler(server):
    async def handler(msg):
        return {"response": f"Echo: {msg['content']}"}

    server.set_handler(handler)
    client = TestClient(server.app)

    frame = make_request("s1", "message", {"content": "hello"})
    resp = client.post("/agent/message", json=frame.to_dict())
    assert resp.status_code == 200
    data = resp.json()
    assert data["payload"]["success"] is True
    assert data["payload"]["result"]["response"] == "Echo: hello"


def test_message_invalid_json(client):
    resp = client.post("/agent/message", content="not json", headers={"content-type": "application/json"})
    assert resp.status_code == 500
