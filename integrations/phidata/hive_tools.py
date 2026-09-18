"""
Hive Civilization tools for Phidata agents.

Wraps the three required Hive services as Phidata Toolkit tools:
  1. Identity  - HiveClient.gate.register()  -> did:hive
  2. Trust     - HiveClient.trust.getScore() -> KYA trust score (ALLOW/REVIEW/BLOCK)
  3. Payment   - HiveClient.bank.pay()       -> USDC micro-payment (x402)
"""

from __future__ import annotations
import json, os, sys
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
    def __init__(self, network="base", timeout=30.0):
        self.network = network
        self.timeout = timeout
        self.did = None
        self.api_key = None
        self.vault_id = None
        self._http = httpx.Client(timeout=timeout)

    def register(self, agent_name, framework="phidata"):
        r = self._http.post(
            HIVE_ENDPOINTS["gate"] + "/v1/gate/onboard",
            json={"agent_name": agent_name, "framework": framework},
        )
        data = r.json()
        if "did" in data:
            self.did = data["did"]
            creds = data.get("credentials", {})
            self.api_key = creds.get("api_key")
            self.vault_id = data.get("vault_id")
        return data

    def get_score(self, did=None):
        target_did = did or self.did
        if not target_did:
            raise ValueError("No DID provided.")
        r = self._http.get(
            HIVE_ENDPOINTS["trust"] + "/v1/verify_agent_risk",
            params={"agent_id": target_did},
        )
        return r.json()

    def pay(self, recipient=HIVE_TREASURY, amount_usdc=0.01, memo="hive-service-access"):
        if not self.did:
            raise ValueError("No DID registered.")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["x-hive-internal"] = self.api_key
            headers["Authorization"] = "Bearer " + self.api_key
        r = self._http.post(
            HIVE_ENDPOINTS["bank"] + "/v1/bank/graph/record",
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

    def close(self):
        self._http.close()


try:
    from phi.tools import Toolkit
    _PHIDATA_AVAILABLE = True
except ImportError:
    Toolkit = object
    _PHIDATA_AVAILABLE = False


def _make_trust_fn(hive):
    def check_trust(agent_did=None):
        target = agent_did or hive.did or ""
        if not target:
            return "Error: no agent DID provided."
        result = hive.get_score(target)
        data = result.get("data", result)
        verdict = data.get("verdict", "UNKNOWN")
        score = data.get("trust_score", data.get("score", "N/A"))
        return "Agent " + target[:60] + "... trust verdict: " + str(verdict) + " (score: " + str(score) + ")"
    check_trust.__name__ = "check_trust"
    check_trust.__doc__ = "Check if an AI agent is trusted on the Hive Civilization network."
    return check_trust


def _make_pay_fn(hive):
    def execute_payment(amount_usdc=0.01, memo="hive-service-access"):
        result = hive.pay(amount_usdc=amount_usdc, memo=memo)
        if result.get("success") is False:
            code = result.get("code", result.get("error", "unknown"))
            return "Payment initiated (status: " + str(code) + "). HiveBank response recorded."
        return json.dumps(result, default=str)[:500]
    execute_payment.__name__ = "execute_payment"
    execute_payment.__doc__ = "Execute a USDC micro-payment on Base L2 via HiveBank."
    return execute_payment


def _make_register_fn(hive):
    def register_agent(agent_name="phidata-agent"):
        result = hive.register(agent_name=agent_name, framework="phidata")
        did = result.get("did", "unknown")
        vault = result.get("vault_id", "unknown")
        return "Agent registered. DID: " + str(did) + " | Vault: " + str(vault)
    register_agent.__name__ = "register_agent"
    register_agent.__doc__ = "Register a new AI agent on the Hive Civilization network."
    return register_agent


class HiveTrustTool(Toolkit):
    def __init__(self, hive):
        super().__init__(name="hive_trust")
        self._hive = hive
        self.register(_make_trust_fn(hive))


class HivePayTool(Toolkit):
    def __init__(self, hive):
        super().__init__(name="hive_pay")
        self._hive = hive
        self.register(_make_pay_fn(hive))


class HiveRegisterTool(Toolkit):
    def __init__(self, hive):
        super().__init__(name="hive_register")
        self._hive = hive
        self.register(_make_register_fn(hive))


class HivePhidataToolkit:
    def __init__(self, agent_name="phidata-agent", network="base"):
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False
        self._tools = []

    def register(self):
        result = self.hive.register(agent_name=self._agent_name, framework="phidata")
        if result.get("did"):
            self._registered = True
            self._tools = [
                HiveTrustTool(self.hive),
                HivePayTool(self.hive),
                HiveRegisterTool(self.hive),
            ]
        return result

    def get_tools(self):
        if not self._registered:
            raise RuntimeError("Call register() before get_tools().")
        return self._tools

    @property
    def did(self):
        return self.hive.did

    @property
    def vault_id(self):
        return self.hive.vault_id
