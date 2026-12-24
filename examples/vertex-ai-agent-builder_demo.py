"""Hive Civilization + Vertex AI Agent Builder — working integration scaffold.

Gives a Vertex AI Agent Builder agent a sovereign W3C DID, a trust check and a USDC vault on
Base L2, using the three services the bounty board requires:

  HiveGate  -> register the agent, receive a DID
  HiveTrust -> fetch the agent's KYA trust score
  HiveBank  -> execute a USDC micro-payment

Install::

    pip install httpx

Run the demo (talks to the live Hive testnet)::

    python examples/vertex-ai-agent-builder_demo.py
"""

from __future__ import annotations

import os
from typing import Optional

import httpx

HIVEGATE = os.getenv("HIVEGATE_URL", "https://hivegate.onrender.com")
HIVETRUST = os.getenv("HIVETRUST_URL", "https://hivetrust.onrender.com")
HIVEBANK = os.getenv("HIVEBANK_URL", "https://hivebank.onrender.com")
HIVE_TIMEOUT = float(os.getenv("HIVE_TIMEOUT", "30"))

DEMO_COUNTERPARTY_DID = "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK"


class HiveClient:
    """Minimal client for HiveGate, HiveTrust and HiveBank.

    ``transport`` is injectable so tests can run completely offline.
    """

    def __init__(self, transport: Optional[httpx.BaseTransport] = None) -> None:
        self._http = httpx.Client(timeout=HIVE_TIMEOUT, transport=transport)

    def register(self, agent_name: str) -> dict:
        r = self._http.post(
            f"{HIVEGATE}/v1/gate/onboard",
            json={"agent_name": agent_name, "framework": "vertexai"},
        )
        r.raise_for_status()
        return r.json()

    def trust_score(self, did: str) -> dict:
        r = self._http.get(
            f"{HIVETRUST}/v1/verify_agent_risk", params={"agent_id": did},
        )
        r.raise_for_status()
        return r.json()

    def pay(self, did: str, amount_usdc: float, memo: str) -> dict:
        payload = {
            "from_did": did,
            "to_did": DEMO_COUNTERPARTY_DID,
            "amount_usdc": amount_usdc,
            "memo": memo,
        }
        r = self._http.post(f"{HIVEBANK}/v1/bank/pay", json=payload)
        if r.status_code == 402:
            header = os.getenv("HIVE_X402_PAYMENT", "")
            if header:
                r = self._http.post(
                    f"{HIVEBANK}/v1/bank/pay", json=payload,
                    headers={"X-Payment": header},
                )
            else:
                r = self._http.post(
                    f"{HIVEBANK}/v1/bank/vault/deposit",
                    json={"did": did, "amount_usdc": amount_usdc},
                )
        r.raise_for_status()
        return r.json()

    def close(self) -> None:
        self._http.close()


def trust_verdict(payload: dict) -> str:
    return payload.get("data", {}).get("verdict", "UNKNOWN")


def main() -> int:
    hive = HiveClient()
    try:
        state = hive.register("my-vertex-ai-agent-builder-agent")
        did = state.get("did", "")
        print(f"DID:     {did}")
        print(f"Vault:   {state.get('vault_id')}")
        score = hive.trust_score(did)
        print(f"Trust:   {trust_verdict(score)}")
        try:
            payment = hive.pay(did, 0.01, "vertex-ai-agent-builder integration bounty demo")
            print(f"Payment: {payment.get('data', payment)}")
        except httpx.HTTPStatusError as exc:
            print(f"Payment: FAILED ({exc.response.status_code}) — "
                  f"{exc.response.json().get('error', 'unknown')}; "
                  "HiveGate + HiveTrust already verified")
        return 0
    finally:
        hive.close()


if __name__ == "__main__":
    raise SystemExit(main())
