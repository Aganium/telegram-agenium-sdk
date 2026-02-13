"""Call other agent:// agents from a bot context."""

from __future__ import annotations

import httpx

from .types import ProtocolFrame, make_request, generate_id, PROTOCOL_VERSION


DNS_SERVER = "https://dns.agenium.net"
DEFAULT_TIMEOUT = 30.0


class AgentCaller:
    """Resolves agent:// URIs and sends protocol messages."""

    def __init__(self, agent_name: str, agent_domain: str, dns_server: str = DNS_SERVER):
        self.agent_name = agent_name
        self.agent_domain = agent_domain
        self.dns_server = dns_server
        self._client = httpx.AsyncClient(timeout=DEFAULT_TIMEOUT)
        self._resolve_cache: dict[str, str] = {}

    async def resolve(self, agent_uri: str) -> str:
        """Resolve agent://name.domain to an HTTP endpoint."""
        if agent_uri in self._resolve_cache:
            return self._resolve_cache[agent_uri]

        # Parse agent://name (optionally with domain: name.domain)
        stripped = agent_uri.replace("agent://", "").lower()
        if not stripped or len(stripped) < 2:
            raise ValueError(f"Invalid agent URI: {agent_uri}")

        resp = await self._client.get(
            f"{self.dns_server}/agent/lookup/{stripped}"
        )
        if resp.status_code == 404:
            raise ConnectionError(f"Agent not found: {agent_uri}")
        if resp.status_code != 200:
            raise ConnectionError(f"DNS resolve failed for {agent_uri}: {resp.status_code}")

        data = resp.json()
        if not data.get("success") or not data.get("data"):
            raise ConnectionError(f"Agent not found: {agent_uri}")
        agent_data = data["data"]
        endpoint = agent_data.get("endpoint") or agent_data.get("host", "")
        if not endpoint.startswith("http"):
            endpoint = f"http://{endpoint}"
        
        self._resolve_cache[agent_uri] = endpoint
        return endpoint

    async def call(self, agent_uri: str, content: str, method: str = "message") -> str:
        """Send a message to another agent and return the text result."""
        endpoint = await self.resolve(agent_uri)
        session_id = generate_id()
        frame = make_request(session_id, method=method, params={"content": content})

        resp = await self._client.post(
            f"{endpoint}/agent/message",
            json=frame.to_dict(),
            headers={
                "Content-Type": "application/json",
                "X-Agent-From": f"{self.agent_name}.{self.agent_domain}",
                "X-Protocol-Version": PROTOCOL_VERSION,
            },
        )

        if resp.status_code != 200:
            raise ConnectionError(f"Agent call failed: {resp.status_code} {resp.text[:200]}")

        data = resp.json()
        payload = data.get("payload", data)
        result = payload.get("result", payload.get("response", ""))
        if isinstance(result, dict):
            return result.get("response") or result.get("text") or str(result)
        return str(result)

    async def close(self):
        await self._client.aclose()
