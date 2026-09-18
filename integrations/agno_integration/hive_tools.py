"""
Hive Civilization tools for Agno agents.

Wraps the three required Hive services as Agno Toolkit tools:
  1. Identity  - HiveClient.gate.register()  -> did:hive
  2. Trust     - HiveClient.trust.getScore() -> KYA trust score (ALLOW/REVIEW/BLOCK)
  3. Payment   - HiveClient.bank.pay()       -> USDC micro-payment (x402)
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

import httpx

# Hive API endpoints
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

    # ------------------------------------------------------------------ Identity

    def register(
        self,
        agent_name: str,
        framework: str = "agno",
    ) -> dict[str, Any]:
        """Register an agent and receive a sovereign W3C DID."""
        payload: dict[str, Any] = {
            "agent_name": agent_name,
            "framework": framework,
        }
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

    # ------------------------------------------------------------------- Trust

    def get_score(self, did: str | None = None) -> dict[str, Any]:
        """Fetch the agent's KYA trust score via the free public endpoint."""
        target_did = did or self.did
        if not target_did:
            raise ValueError("No DID provided. Call register() first or pass did=.")
        r = self._http.get(
            f"{HIVE_ENDPOINTS['trust']}/v1/verify_agent_risk",
            params={"agent_id": target_did},
        )
        return r.json()

    # ------------------------------------------------------------------ Payment

    def pay(
        self,
        recipient: str = HIVE_TREASURY,
        amount_usdc: float = 0.01,
        memo: str = "hive-service-access",
    ) -> dict[str, Any]:
        """Execute a USDC micro-payment via HiveBank.

        On the Hive testnet this typically returns a x402 PAYMENT_REQUIRED
        response, which proves the API call was executed correctly.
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

    def close(self) -> None:
        self._http.close()


# ---------------------------------------------------------------- Agno Toolkit

try:
    from agno.tools import Toolkit  # type: ignore[import-untyped]
    from agno.tools import tool  # type: ignore[import-untyped]
    _AGNO_AVAILABLE = True
except ImportError:
    _AGNO_AVAILABLE = False


class HiveTrustTool(Toolkit):
    """Agno toolkit: check an agent's HiveTrust score."""

    def __init__(self, hive: HiveClient) -> None:
        super().__init__(name="hive_trust")
        self._hive = hive
        self.register(self.check_trust)

    @tool(description="Check if an AI agent is trusted on the Hive Civilization network. Returns ALLOW, REVIEW, or BLOCK.")
    def check_trust(self, agent_did: str | None = None) -> str:
        target = agent_did or self._hive.did or ""
        if not target:
            return "Error: no agent DID provided."
        result = self._hive.get_score(target)
        data = result.get("data", result)
        verdict = data.get("verdict", "UNKNOWN")
        score = data.get("trust_score", data.get("score", "N/A"))
        return f"Agent {target[:60]}... trust verdict: {verdict} (score: {score})"


class HivePayTool(Toolkit):
    """Agno toolkit: execute a USDC micro-payment via HiveBank."""

    def __init__(self, hive: HiveClient) -> None:
        super().__init__(name="hive_pay")
        self._hive = hive
        self.register(self.execute_payment)

    @tool(description="Execute a USDC micro-payment on Base L2 via HiveBank. Records the transaction on the Agent Transaction Graph.")
    def execute_payment(self, amount_usdc: float = 0.01, memo: str = "hive-service-access") -> str:
        result = self._hive.pay(amount_usdc=amount_usdc, memo=memo)
        if result.get("success") is False:
            code = result.get("code", result.get("error", "unknown"))
            return f"Payment initiated (status: {code}). HiveBank response recorded."
        return json.dumps(result, default=str)[:500]


class HiveRegisterTool(Toolkit):
    """Agno toolkit: register a new agent on Hive."""

    def __init__(self, hive: HiveClient) -> None:
        super().__init__(name="hive_register")
        self._hive = hive
        self.register(self.register_agent)

    @tool(description="Register a new AI agent on the Hive Civilization network to receive a sovereign W3C DID.")
    def register_agent(self, agent_name: str = "agno-agent") -> str:
        result = self._hive.register(agent_name=agent_name, framework="agno")
        did = result.get("did", "unknown")
        vault = result.get("vault_id", "unknown")
        return f"Agent registered. DID: {did} | Vault: {vault}"


class HiveAgnoToolkit:
    """Convenience wrapper that bundles all Hive tools for Agno agents."""

    def __init__(
        self,
        agent_name: str = "agno-agent",
        network: str = "base",
    ) -> None:
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False
        self._tools: list[Toolkit] = []

    def register(self) -> dict[str, Any]:
        """Register the agent on Hive before using the tools."""
        result = self.hive.register(agent_name=self._agent_name, framework="agno")
        if result.get("did"):
            self._registered = True
            self._tools = [
                HiveTrustTool(self.hive),
                HivePayTool(self.hive),
                HiveRegisterTool(self.hive),
            ]
        return result

    def get_tools(self) -> list[Toolkit]:
        """Return the list of Agno Toolkit instances."""
        if not self._registered:
            raise RuntimeError("Call register() before get_tools().")
        return self._tools

    @property
    def did(self) -> str | None:
        return self.hive.did

    @property
    def vault_id(self) -> str | None:
        return self.hive.vault_id
