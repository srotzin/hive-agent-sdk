"""
Hive Civilization tools for Eliza.

Wraps the three required Hive services as Eliza-compatible actions:
  1. Identity  - HiveClient.gate.register()  -> did:key
  2. Trust     - HiveClient.trust.getScore() -> KYA trust score
  3. Payment   - HiveClient.bank.pay()       -> USDC micro-payment
"""

from __future__ import annotations

import json
from typing import Any

import httpx

HIVE_ENDPOINTS = {
    "gate": "https://hivegate.onrender.com",
    "trust": "https://hivetrust.onrender.com",
    "law": "https://hivelaw.onrender.com",
    "bank": "https://hivebank.onrender.com",
}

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

    def register(
        self,
        agent_name: str,
        framework: str = "eliza",
        operator_email: str | None = None,
    ) -> dict[str, Any]:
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

    def get_score(self, did: str | None = None) -> dict[str, Any]:
        target_did = did or self.did
        if not target_did:
            raise ValueError("No DID provided. Call register() first or pass did=.")
        r = self._http.get(
            f"{HIVE_ENDPOINTS['trust']}/v1/verify_agent_risk",
            params={"agent_id": target_did},
        )
        return r.json()

    def pay(
        self,
        recipient: str = HIVE_TREASURY,
        amount_usdc: float = 0.01,
        memo: str = "hive-service-access",
    ) -> dict[str, Any]:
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


class HiveElizaAction:
    """Eliza-compatible action wrapper for a Hive service call."""

    def __init__(self, name: str, description: str, handler: Any) -> None:
        self.name = name
        self.description = description
        self.handler = handler

    def execute(self, **kwargs: Any) -> str:
        result = self.handler(**kwargs)
        if isinstance(result, dict):
            return json.dumps(result, default=str)[:500]
        return str(result)


class HiveElizaPlugin:
    """Eliza plugin that bundles Hive identity, trust, and payment actions."""

    def __init__(
        self,
        agent_name: str = "eliza-agent",
        network: str = "base",
    ) -> None:
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False

    def register(self) -> dict[str, Any]:
        result = self.hive.register(agent_name=self._agent_name, framework="eliza")
        if result.get("did"):
            self._registered = True
        return result

    def get_actions(self) -> list[HiveElizaAction]:
        if not self._registered:
            raise RuntimeError("Call register() before get_actions().")
        return [
            HiveElizaAction(
                name="hive_register",
                description="Register a new AI agent on Hive Civilization.",
                handler=self._action_register,
            ),
            HiveElizaAction(
                name="hive_trust_check",
                description="Check an agent's HiveTrust score.",
                handler=self._action_trust,
            ),
            HiveElizaAction(
                name="hive_pay",
                description="Execute a USDC micro-payment via HiveBank.",
                handler=self._action_pay,
            ),
        ]

    def _action_register(self, agent_name: str = "eliza-agent") -> str:
        result = self.hive.register(agent_name=agent_name, framework="eliza")
        did = result.get("did", "unknown")
        vault = result.get("vault_id", "unknown")
        return f"Agent registered. DID: {did} | Vault: {vault}"

    def _action_trust(self, agent_did: str | None = None) -> str:
        target = agent_did or self.hive.did or ""
        if not target:
            return "Error: no agent DID provided."
        result = self.hive.get_score(target)
        data = result.get("data", result)
        verdict = data.get("verdict", "UNKNOWN")
        score = data.get("trust_score", data.get("score", "N/A"))
        return f"Agent {target[:40]}... trust verdict: {verdict} (score: {score})"

    def _action_pay(self, amount_usdc: float = 0.01, memo: str = "eliza-payment") -> str:
        result = self.hive.pay(amount_usdc=amount_usdc, memo=memo)
        if result.get("success") is False:
            code = result.get("code", result.get("error", "unknown"))
            return f"Payment initiated (status: {code}). HiveBank response recorded."
        return json.dumps(result, default=str)[:500]

    @property
    def did(self) -> str | None:
        return self.hive.did

    @property
    def vault_id(self) -> str | None:
        return self.hive.vault_id
