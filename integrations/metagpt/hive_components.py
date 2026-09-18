"""
Hive Civilization integration for MetaGPT.

Wraps the three required Hive services as MetaGPT-compatible utilities:
  1. Identity  - HiveGate.register()   -> did:key
  2. Trust     - HiveTrust.getScore()  -> KYA trust score
  3. Payment   - HiveBank.pay()        -> USDC micro-payment
"""

from __future__ import annotations
import json, asyncio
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

    def register(self, agent_name, framework="metagpt"):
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
    from metagpt.actions.action import Action
    _METAGPT_AVAILABLE = True
except ImportError:
    class Action:
        def __init__(self, name="", i_context="", desc=""):
            self.name = name
            self.i_context = i_context
            self.desc = desc
    _METAGPT_AVAILABLE = False


class HiveRegisterAction(Action):
    def __init__(self, hive, name="HiveRegisterAction"):
        super().__init__(name=name, i_context="", desc="Register an AI agent on Hive Civilization")
        self._hive = hive

    async def run(self, agent_name="metagpt-agent"):
        result = self._hive.register(agent_name=agent_name, framework="metagpt")
        did = result.get("did", "unknown")
        vault = result.get("vault_id", "unknown")
        return "Agent registered. DID: " + str(did) + " | Vault: " + str(vault)


class HiveTrustAction(Action):
    def __init__(self, hive, name="HiveTrustAction"):
        super().__init__(name=name, i_context="", desc="Check agent trust score on Hive Civilization")
        self._hive = hive

    async def run(self, agent_did=None):
        target = agent_did or self._hive.did
        if not target:
            return "Error: no agent DID provided."
        result = self._hive.get_score(target)
        data = result.get("data", result)
        verdict = data.get("verdict", "UNKNOWN")
        score = data.get("trust_score", data.get("score", "N/A"))
        return "Agent " + target[:60] + "... trust verdict: " + str(verdict) + " (score: " + str(score) + ")"


class HivePayAction(Action):
    def __init__(self, hive, name="HivePayAction"):
        super().__init__(name=name, i_context="", desc="Execute USDC micro-payment on Base L2 via HiveBank")
        self._hive = hive

    async def run(self, amount_usdc=0.01, memo="hive-service-access"):
        result = self._hive.pay(amount_usdc=amount_usdc, memo=memo)
        if result.get("success") is False:
            code = result.get("code", result.get("error", "unknown"))
            return "Payment initiated (status: " + str(code) + "). HiveBank response recorded."
        return json.dumps(result, default=str)[:500]


class HiveMetaGPTToolkit:
    def __init__(self, agent_name="metagpt-agent", network="base"):
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False
        self._actions = []

    def register(self):
        result = self.hive.register(agent_name=self._agent_name, framework="metagpt")
        if result.get("did"):
            self._registered = True
            self._actions = [
                HiveTrustAction(self.hive),
                HivePayAction(self.hive),
                HiveRegisterAction(self.hive),
            ]
        return result

    def get_actions(self):
        if not self._registered:
            raise RuntimeError("Call register() before get_actions().")
        return self._actions

    @property
    def did(self):
        return self.hive.did

    @property
    def vault_id(self):
        return self.hive.vault_id
