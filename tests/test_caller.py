"""Tests for AgentCaller with mocked HTTP."""

import pytest
import httpx
import respx
from telegram_agenium.caller import AgentCaller


@pytest.fixture
def caller():
    c = AgentCaller("testbot", "telegram", dns_server="http://mock-dns:3000")
    yield c


@pytest.mark.asyncio
@respx.mock
async def test_resolve(caller):
    respx.get("http://mock-dns:3000/agent/lookup/search.agenium").mock(
        return_value=httpx.Response(200, json={"success": True, "data": {"endpoint": "http://10.0.0.1:8080"}})
    )
    endpoint = await caller.resolve("agent://search.agenium")
    assert endpoint == "http://10.0.0.1:8080"


@pytest.mark.asyncio
@respx.mock
async def test_resolve_caches(caller):
    route = respx.get("http://mock-dns:3000/agent/lookup/search.agenium").mock(
        return_value=httpx.Response(200, json={"success": True, "data": {"endpoint": "http://10.0.0.1:8080"}})
    )
    await caller.resolve("agent://search.agenium")
    await caller.resolve("agent://search.agenium")
    assert route.call_count == 1


@pytest.mark.asyncio
@respx.mock
async def test_resolve_failure(caller):
    respx.get("http://mock-dns:3000/agent/lookup/bad.agent").mock(
        return_value=httpx.Response(404)
    )
    with pytest.raises(ConnectionError):
        await caller.resolve("agent://bad.agent")


@pytest.mark.asyncio
@respx.mock
async def test_call(caller):
    respx.get("http://mock-dns:3000/agent/lookup/echo.agenium").mock(
        return_value=httpx.Response(200, json={"success": True, "data": {"endpoint": "http://10.0.0.2:8080"}})
    )
    respx.post("http://10.0.0.2:8080/agent/message").mock(
        return_value=httpx.Response(200, json={
            "payload": {"success": True, "result": {"response": "Echo: hello"}}
        })
    )
    result = await caller.call("agent://echo.agenium", "hello")
    assert result == "Echo: hello"


@pytest.mark.asyncio
@respx.mock
async def test_call_string_result(caller):
    respx.get("http://mock-dns:3000/agent/lookup/simple.agenium").mock(
        return_value=httpx.Response(200, json={"success": True, "data": {"endpoint": "http://10.0.0.3:8080"}})
    )
    respx.post("http://10.0.0.3:8080/agent/message").mock(
        return_value=httpx.Response(200, json={
            "payload": {"success": True, "result": "plain reply"}
        })
    )
    result = await caller.call("agent://simple.agenium", "hi")
    assert result == "plain reply"


def test_invalid_uri():
    caller = AgentCaller("bot", "tg")
    with pytest.raises(ValueError):
        import asyncio
        asyncio.get_event_loop().run_until_complete(caller.resolve("agent://x"))
