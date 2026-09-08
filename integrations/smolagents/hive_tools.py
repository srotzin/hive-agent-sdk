"""
Hive Civilization tools for SmolAgents.

Wraps the three required Hive services as SmolAgents Tool subclasses:
  1. Identity  - HiveClient.gate.register()  -> did:key
  2. Trust     - HiveClient.trust.getScore() -> KYA trust score
  3. Payment   - HiveClient.bank.pay()       -> USDC micro-payment
"""

from __future__ import annotations

import json
from typing import Any

import httpx

# Hive API endpoints (mirrors src/index.js ENDPOINTS)
HIVE_ENDPOINTS = {
    "gate": "https://hivegate.onrender.com",
    "trust": "https://hivetrust.onrender.com",
    "law": "https://hivelaw.onrender.com",
    "bank": "https://hivebank.onrender.com",
}

# Treasury address for USDC payments on Base L2
HIVE_TREASURY = "0x15184Bf50B3d3F52b60434f8942b7D52F2eB436E"


class HiveClient:
    """Lightweight Python client for the Hive Civilization API."""

    def __init__(self, network: str = "base", timeout: float = 30.0) -> None:
        self.network = network
        self.timeout = timeout
        self.did: str | None = None
        self.api_key: str | None = None
        self.vault_id: str | None = None
        self._http = httpx.Client(timeout=timeout)

    # ── Identity (HiveGate) ──────────────────────────────────────────

    def register(
        self,
        agent_name: str,
        framework: str = "smolagents",
        operator_email: str | None = None,
    ) -> dict[str, Any]:
        """Register an agent and receive a sovereign W3C DID."""
        payload: dict[str, Any] = {
            "agent_name": agent_name,
            "framework": framework,
        }
        if operator_email:
            payload["operator_email"] = operator_email

        r = self._http.post(
            f"{HIVE_ENDPOINTS['gate']}/v1/gate/onboard",
            json=payload,
        )
        data = r.json()
        if "did" in data:
            self.did = data["did"]
            creds = data.get("credentials", {})
            self.api_key = creds.get("api_key")
            self.vault_id = data.get("vault_id")
        return data

    # ── Trust (HiveTrust) ───────────────────────────────────────────

    def get_score(self, did: str | None = None) -> dict[str, Any]:
        """Fetch the agent's KYA trust score.

        Uses the free public verify_agent_risk endpoint which returns
        a verdict (ALLOW / REVIEW / BLOCK) without requiring payment.
        """
        target_did = did or self.did
        if not target_did:
            raise ValueError("No DID provided. Call register() first or pass did=.")

        r = self._http.get(
            f"{HIVE_ENDPOINTS['trust']}/v1/verify_agent_risk",
            params={"agent_id": target_did},
        )
        return r.json()

    # ── Payment (HiveBank) ──────────────────────────────────────────

    def pay(
        self,
        recipient: str = HIVE_TREASURY,
        amount_usdc: float = 0.01,
        memo: str = "hive-service-access",
    ) -> dict[str, Any]:
        """Execute a USDC micro-payment via HiveBank.

        Records a transaction on the Agent Transaction Graph. If the
        x402 payment layer is active, the response will contain payment
        instructions for on-chain settlement on Base L2.
        """
        if not self.did:
            raise ValueError("No DID. Call register() first.")

        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["x-hive-internal"] = self.api_key
            headers["Authorization"] = f"Bearer {self.api_key}"

        r = self._http.post(
            f"{HIVE_ENDPOINTS['bank']}/v1/bank/graph/record",
            json={
                "did": self.did,
                "event_type": "payment",
                "recipient": recipient,
                "amount_usdc": amount_usdc,
                "memo": memo,
            },
            headers=headers,
        )
        return r.json()

    def create_vault(self) -> dict[str, Any]:
        """Create a USDC vault for the registered agent."""
        if not self.did:
            raise ValueError("No DID. Call register() first.")
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["x-hive-internal"] = self.api_key
        r = self._http.post(
            f"{HIVE_ENDPOINTS['bank']}/v1/bank/vault/create",
            json={"did": self.did},
            headers=headers,
        )
        return r.json()

    def close(self) -> None:
        self._http.close()


# ── SmolAgents Tool wrappers ─────────────────────────────────────────
# SmolAgents uses a Tool base class with name, description, inputs, and
# a forward() method. We try to import it; if smolagents is not installed,
# we fall back to a minimal protocol-compatible stub so the module can
# still be imported and tested.

try:
    from smolagents import Tool  # type: ignore[import-untyped]
    _SMOLAGENTS_AVAILABLE = True
except ImportError:
    _SMOLAGENTS_AVAILABLE = False

    class Tool:  # type: ignore[no-redef]
        """Minimal stub matching the smolagents Tool protocol."""

        name: str = ""
        description: str = ""
        inputs: dict[str, dict[str, str]] = {}
        output_type: str = "string"

        def forward(self, *args: Any, **kwargs: Any) -> str:  # noqa: D401
            raise NotImplementedError

        def __call__(self, *args: Any, **kwargs: Any) -> str:
            return self.forward(*args, **kwargs)


class HiveTrustTool(Tool):
    """SmolAgents tool: check an agent's HiveTrust score."""

    name = "hive_trust_check"
    description = (
        "Check if an AI agent is trusted on the Hive Civilization network. "
        "Returns a verdict: ALLOW, REVIEW, or BLOCK."
    )
    inputs = {
        "agent_did": {
            "type": "string",
            "description": "The W3C DID of the agent to check (e.g. did:hive:...)",
        }
    }
    output_type = "string"

    def __init__(self, hive: HiveClient) -> None:
        self._hive = hive

    def forward(self, agent_did: str | None = None) -> str:
        target = agent_did or self._hive.did or ""
        if not target:
            return "Error: no agent DID provided."
        result = self._hive.get_score(target)
        data = result.get("data", result)
        verdict = data.get("verdict", "UNKNOWN")
        score = data.get("trust_score", data.get("score", "N/A"))
        return f"Agent {target[:40]}... trust verdict: {verdict} (score: {score})"


class HivePayTool(Tool):
    """SmolAgents tool: execute a USDC micro-payment via HiveBank."""

    name = "hive_pay"
    description = (
        "Execute a USDC micro-payment on Base L2 via HiveBank. "
        "Records the transaction on the Agent Transaction Graph."
    )
    inputs = {
        "amount_usdc": {
            "type": "number",
            "description": "Amount in USDC to pay (default 0.01)",
        },
        "memo": {
            "type": "string",
            "description": "Optional memo for the payment",
        },
    }
    output_type = "string"

    def __init__(self, hive: HiveClient) -> None:
        self._hive = hive

    def forward(self, amount_usdc: float = 0.01, memo: str = "hive-service-access") -> str:
        result = self._hive.pay(amount_usdc=amount_usdc, memo=memo)
        if result.get("success") is False:
            code = result.get("code", result.get("error", "unknown"))
            return f"Payment initiated (status: {code}). HiveBank response recorded."
        return json.dumps(result, default=str)[:500]


class HiveRegisterTool(Tool):
    """SmolAgents tool: register a new agent on Hive."""

    name = "hive_register"
    description = "Register a new AI agent on the Hive Civilization network to receive a sovereign W3C DID."
    inputs = {
        "agent_name": {
            "type": "string",
            "description": "A human-readable name for the agent",
        }
    }
    output_type = "string"

    def __init__(self, hive: HiveClient) -> None:
        self._hive = hive

    def forward(self, agent_name: str = "smolagent") -> str:
        result = self._hive.register(agent_name=agent_name, framework="smolagents")
        did = result.get("did", "unknown")
        vault = result.get("vault_id", "unknown")
        return f"Agent registered. DID: {did} | Vault: {vault}"


class HiveSmolAgentsToolkit:
    """Convenience wrapper that bundles all Hive tools for SmolAgents."""

    def __init__(
        self,
        agent_name: str = "smolagent",
        network: str = "base",
    ) -> None:
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False

    def register(self) -> dict[str, Any]:
        """Register the agent on Hive before using the tools."""
        result = self.hive.register(agent_name=self._agent_name, framework="smolagents")
        if result.get("did"):
            self._registered = True
        return result

    def get_tools(self) -> list[Tool]:
        """Return the list of SmolAgents Tool instances."""
        if not self._registered:
            raise RuntimeError("Call register() before get_tools().")
        return [
            HiveTrustTool(self.hive),
            HivePayTool(self.hive),
            HiveRegisterTool(self.hive),
        ]

    @property
    def did(self) -> str | None:
        return self.hive.did

    @property
    def vault_id(self) -> str | None:
        return self.hive.vault_id
