"""
Hive Civilization integration for Semantic Kernel.
"""

from __future__ import annotations

import json
from typing import Any, Optional

import httpx

HIVE_ENDPOINTS = {
    "gate": "https://hivegate.onrender.com",
    "trust": "https://hivetrust.onrender.com",
    "law": "https://hivelaw.onrender.com",
    "bank": "https://hivebank.onrender.com",
}

HIVE_TREASURY = "0x15184Bf50B3d3F52b60434f8942b7D52F2eB436E"


class HiveClient:
    def __init__(self, network: str = "base", timeout: float = 30.0) -> None:
        self.network = network
        self.timeout = timeout
        self.did: Optional[str] = None
        self.api_key: Optional[str] = None
        self.vault_id: Optional[str] = None
        self._http = httpx.Client(timeout=timeout)

    def register(self, agent_name: str, framework: str = "semantic-kernel", operator_email: Optional[str] = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"agent_name": agent_name, "framework": framework}
        if operator_email:
            payload["operator_email"] = operator_email
        r = self._http.post(f"{HIVE_ENDPOINTS['gate']}/v1/gate/onboard", json=payload)
        data = r.json()
        if "did" in data:
            self.did = data["did"]
            creds = data.get("credentials", {})
            self.api_key = creds.get("api_key")
            self.vault_id = data.get("vault_id")
        return data

    def get_score(self, did: Optional[str] = None) -> dict[str, Any]:
        target_did = did or self.did
        if not target_did:
            raise ValueError("No DID provided.")
        r = self._http.get(f"{HIVE_ENDPOINTS['trust']}/v1/verify_agent_risk", params={"agent_id": target_did})
        return r.json()

    def pay(self, recipient: str = HIVE_TREASURY, amount_usdc: float = 0.01, memo: str = "hive-service-access") -> dict[str, Any]:
        if not self.did:
            raise ValueError("No DID registered.")
        payload = {"sender_did": self.did, "recipient": recipient, "amount": amount_usdc, "memo": memo, "network": self.network}
        if self.api_key:
            payload["api_key"] = self.api_key
        r = self._http.post(f"{HIVE_ENDPOINTS['bank']}/v1/bank/graph/record", json=payload)
        return r.json()

    def close(self) -> None:
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class HiveSemanticKernelTool:
    def __init__(self, hive: Optional[HiveClient] = None, agent_name: str = "sk-agent"):
        self.hive = hive or HiveClient()
        self.agent_name = agent_name

    def register_agent(self) -> dict[str, Any]:
        return self.hive.register(agent_name=self.agent_name, framework="semantic-kernel")

    def check_trust(self) -> dict[str, Any]:
        return self.hive.get_score()

    def make_payment(self, amount: float = 0.01, memo: str = "sk-service") -> dict[str, Any]:
        return self.hive.pay(amount_usdc=amount, memo=memo)
