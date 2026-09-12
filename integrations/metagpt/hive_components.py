"""
Hive Civilization integration for MetaGPT.

Wraps the three required Hive services as MetaGPT-compatible utilities:
  1. Identity  - HiveGate.register()   -> did:key
  2. Trust     - HiveTrust.getScore()  -> KYA trust score
  3. Payment   - HiveBank.pay()        -> USDC micro-payment
"""

from __future__ import annotations

import json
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

    def register(
        self,
        agent_name: str,
        framework: str = "metagpt",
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

    def get_score(self, did: str | None = None) -> dict[str, Any]:
        """Fetch the agent's KYA trust score."""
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
        """Execute a USDC micro-payment via HiveBank."""
        if not self.did:
            raise ValueError("No DID registered. Call register() first.")

        payload = {
            "sender_did": self.did,
            "recipient": recipient,
            "amount": amount_usdc,
            "memo": memo,
            "network": self.network,
        }
        if self.api_key:
            payload["api_key"] = self.api_key

        r = self._http.post(
            f"{HIVE_ENDPOINTS['bank']}/v1/bank/graph/record",
            json=payload,
        )
        return r.json()

    def close(self) -> None:
        """Close the HTTP client."""
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class HiveMetaGPTAction:
    """MetaGPT-compatible action that uses Hive services."""

    def __init__(self, hive: HiveClient | None = None, agent_name: str = "metagpt-agent"):
        self.hive = hive or HiveClient()
        self.agent_name = agent_name

    def register_agent(self) -> dict[str, Any]:
        """Register agent via HiveGate."""
        return self.hive.register(agent_name=self.agent_name, framework="metagpt")

    def check_trust(self) -> dict[str, Any]:
        """Check trust score via HiveTrust."""
        return self.hive.get_score()

    def make_payment(self, amount: float = 0.01, memo: str = "metagpt-service") -> dict[str, Any]:
        """Execute payment via HiveBank."""
        return self.hive.pay(amount_usdc=amount, memo=memo)
