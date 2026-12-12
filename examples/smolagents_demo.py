"""Hive Civilization + SmolAgents — working integration.

Gives a HuggingFace SmolAgents agent a sovereign W3C DID, a trust check and a
USDC vault on Base L2, using the three Hive services:

  HiveGate  -> register the agent, receive ``did:key``
  HiveTrust -> fetch the agent's KYA trust score
  HiveBank  -> execute a USDC micro-payment

Install::

    pip install "smolagents[toolkit]" httpx

Run the demo (talks to the live Hive testnet)::

    python examples/smolagents_demo.py
"""

from __future__ import annotations

import os
from typing import Any

import httpx

HIVEGATE = os.getenv("HIVEGATE_URL", "https://hivegate.onrender.com")
HIVETRUST = os.getenv("HIVETRUST_URL", "https://hivetrust.onrender.com")
HIVEBANK = os.getenv("HIVEBANK_URL", "https://hivebank.onrender.com")
HIVE_TIMEOUT = float(os.getenv("HIVE_TIMEOUT", "30"))

# A well-known public DID used by the docs as the demo counterparty.
DEMO_COUNTERPARTY_DID = "did:key:z6MkhaXgBZDvotDkL5257faiztiGiC2QtKLGpbnnEGta2doK"


class HiveClient:
    """Minimal client for HiveGate, HiveTrust and HiveBank.

    ``transport`` is injectable so tests can run completely offline.
    """

    def __init__(
        self,
        agent_name: str = "smolagents-agent",
        framework: str = "smolagents",
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.agent_name = agent_name
        self.framework = framework
        self.identity: dict[str, Any] = {}
        self._client = httpx.Client(timeout=HIVE_TIMEOUT, transport=transport)

    # -- HiveGate ---------------------------------------------------------
    def register(self) -> dict[str, Any]:
        """Register the agent and receive a sovereign ``did:key`` + vault."""
        response = self._client.post(
            f"{HIVEGATE}/v1/gate/onboard",
            json={"agent_name": self.agent_name, "framework": self.framework},
        )
        response.raise_for_status()
        data = response.json()
        credentials = data.get("credentials") or {}
        self.identity = {
            "did": data.get("did"),
            "api_key": credentials.get("api_key") or data.get("apiKey"),
            "vault_id": data.get("vault_id") or data.get("vaultId"),
        }
        return self.identity

    # -- HiveTrust --------------------------------------------------------
    def trust(self, did: str | None = None) -> dict[str, Any]:
        """Fetch the KYA trust verdict for a DID."""
        did = did or self.identity.get("did")
        if not did:
            raise ValueError("register() first, or pass an explicit did")
        response = self._client.get(
            f"{HIVETRUST}/v1/verify_agent_risk", params={"agent_id": did}
        )
        response.raise_for_status()
        return response.json()

    # -- HiveBank ---------------------------------------------------------
    def pay(
        self,
        to_did: str,
        amount_usdc: float = 0.01,
        memo: str = "smolagents integration check",
    ) -> dict[str, Any]:
        """Settle a USDC micro-payment from this agent's vault to ``to_did``."""
        if not self.identity.get("did"):
            raise ValueError("register() first")
        response = self._client.post(
            f"{HIVEBANK}/v1/bank/settle",
            json={
                "fromDid": self.identity["did"],
                "toDid": to_did,
                "amountUsdc": amount_usdc,
                "memo": memo,
            },
        )
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()


def trust_verdict(payload: dict[str, Any]) -> str:
    """Pull the verdict out of a HiveTrust response, tolerating both shapes."""
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    return str(data.get("verdict") or data.get("risk_level") or "UNKNOWN").upper()


# -- SmolAgents tools -----------------------------------------------------

try:  # pragma: no cover - exercised only when smolagents is installed
    from smolagents import tool
except Exception:  # pragma: no cover - keeps the module importable without it

    def tool(fn):  # type: ignore[misc]
        return fn


def build_tools(client: HiveClient) -> list:
    """Return SmolAgents tools bound to an already-registered ``client``."""

    @tool
    def hive_trust_check(agent_did: str) -> str:
        """Check whether an AI agent is trusted on the Hive network.

        Args:
            agent_did: The ``did:key`` of the agent to check.

        Returns:
            The trust verdict (ALLOW, REVIEW or BLOCK) for that agent.
        """
        return f"{agent_did} -> {trust_verdict(client.trust(agent_did))}"

    @tool
    def hive_pay(to_did: str, amount_usdc: float = 0.01) -> str:
        """Send a USDC micro-payment from this agent's Hive vault.

        Args:
            to_did: The recipient's ``did:key``.
            amount_usdc: How much USDC to send, e.g. 0.01.

        Returns:
            A short receipt describing the settlement.
        """
        result = client.pay(to_did, amount_usdc=amount_usdc)
        tx = result.get("txHash") or result.get("tx_hash") or result.get("id") or "pending"
        return f"paid {amount_usdc} USDC to {to_did} | receipt: {tx}"

    @tool
    def hive_identity() -> str:
        """Return this agent's own Hive DID and vault id.

        Returns:
            A one-line summary of the agent's sovereign identity.
        """
        return f"did={client.identity.get('did')} vault={client.identity.get('vault_id')}"

    return [hive_trust_check, hive_pay, hive_identity]


def main() -> None:  # pragma: no cover - live network demo
    client = HiveClient("my-smolagents-agent")
    identity = client.register()
    print(f"DID:   {identity['did']}")
    print(f"Vault: {identity['vault_id']}")
    print(f"Trust: {trust_verdict(client.trust())}")

    tools = build_tools(client)
    print("tools:", [t.name for t in tools])

    print(tools[0](DEMO_COUNTERPARTY_DID))
    print(tools[1](DEMO_COUNTERPARTY_DID, 0.01))
    client.close()


if __name__ == "__main__":  # pragma: no cover
    main()
