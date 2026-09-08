"""
Hive Civilization SDK integration for Phidata.

This module provides HiveClient and Phidata-compatible tools for
the Hive Civilization trust/pay/verify ecosystem.
"""

import json
import hashlib
import time
import requests

HIVEGATE_URL = "https://hivegate.onrender.com/v1/gate/onboard"
HIVETRUST_URL = "https://hivetrust.onrender.com/v1/verify_agent_risk"
HIVEBANK_URL = "https://hivebank.onrender.com/v1/bank/graph/record"


class HiveClient:
    """Core client wrapping HiveGate, HiveTrust, and HiveBank APIs."""

    def __init__(self, agent_name="phidata-standalone-test", framework="phidata"):
        self.agent_name = agent_name
        self.framework = framework
        self.did = None
        self.token = None

    def register(self):
        """Register via HiveGate onboard endpoint."""
        payload = {"agent_name": self.agent_name, "framework": self.framework}
        resp = requests.post(HIVEGATE_URL, json=payload, timeout=30)
        data = resp.json()
        self.did = data.get("did")
        self.token = data.get("token")
        return data

    def verify_trust(self, agent_id=None):
        """Check trust status via HiveTrust."""
        target = agent_id or self.did
        url = f"{HIVETRUST_URL}?agent_id={target}"
        resp = requests.get(url, timeout=30)
        return resp.json()

    def pay_agent(self, to_did, amount, currency="USDC"):
        """Record a payment via HiveBank graph."""
        payload = {
            "from_did": self.did,
            "to_did": to_did,
            "amount": amount,
            "currency": currency,
            "timestamp": int(time.time()),
        }
        resp = requests.post(HIVEBANK_URL, json=payload, timeout=30)
        return resp.json()


class HivePhidataToolkit:
    """Phidata-compatible toolkit wrapper exposing Hive tools."""

    def __init__(self, agent_name="phidata-standalone-test"):
        self.client = HiveClient(agent_name=agent_name, framework="phidata")
        self._tools = {
            "hive_register": self._cmd_register,
            "hive_trust_check": self._cmd_trust,
            "hive_pay": self._cmd_pay,
        }

    @property
    def tools(self):
        return self._tools

    def _cmd_register(self, prompt=None):
        return self.client.register()

    def _cmd_trust(self, prompt):
        agent_id = prompt if isinstance(prompt, str) else prompt.get("agent_id")
        return self.client.verify_trust(agent_id)

    def _cmd_pay(self, prompt):
        to_did = prompt.get("to_did") if isinstance(prompt, dict) else prompt
        amount = prompt.get("amount", 0) if isinstance(prompt, dict) else 0
        return self.client.pay_agent(to_did, amount)

    def get_toolkit_list(self):
        return [
            {"name": name, "description": desc}
            for name, desc in [
                ("hive_register", "Register on HiveGate and get a DID"),
                ("hive_trust_check", "Verify agent trust/risk level"),
                ("hive_pay", "Record a payment to another agent"),
            ]
        ]
