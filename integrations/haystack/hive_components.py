"""
Hive Civilization integration for Haystack (deepset).

Wraps the three required Hive services as Haystack components:
  1. Identity  - HiveGate.register()   -> did:key
  2. Trust     - HiveTrust.getScore()  -> KYA trust score
  3. Payment   - HiveBank.pay()        -> USDC micro-payment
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

    def register(
        self,
        agent_name: str,
        framework: str = "haystack",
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


# ── Haystack Component wrappers ──────────────────────────────────────
# Haystack uses a component-based architecture with @component decorator
# and run() method. We try to import it; if haystack is not installed,
# we fall back to a minimal protocol-compatible stub so the module can
# still be imported and tested.

try:
    from haystack.components import Component  # type: ignore[import-untyped]
    _HAYSTACK_AVAILABLE = True
except ImportError:
    _HAYSTACK_AVAILABLE = False

    class Component:  # type: ignore[no-redef]
        """Minimal stub matching the Haystack Component protocol."""

        outgoing_edges: int = 1

        def run(self, *args: Any, **kwargs: Any) -> Any:
            raise NotImplementedError

    def component(cls):  # type: ignore[no-redef]
        """No-op decorator stub when haystack is unavailable."""
        return cls
else:
    try:
        from haystack.components import component  # type: ignore[import-untyped]
    except ImportError:
        def component(cls):  # type: ignore[no-redef]
            return cls


@component
class HiveRegisterComponent:
    """Haystack component: register a new agent on Hive Civilization.

    Registers the agent via HiveGate and stores the DID, API key, and
    vault ID for use by downstream components.
    """

    def __init__(self, agent_name: str = "haystack-agent", network: str = "base") -> None:
        self.agent_name = agent_name
        self.hive = HiveClient(network=network)

    def run(self, agent_name: str | None = None) -> dict[str, Any]:
        """Register an agent and return the DID and credentials.

        Args:
            agent_name: Override the default agent name.

        Returns:
            Dict with `did`, `vault_id`, and raw registration data.
        """
        name = agent_name or self.agent_name
        result = self.hive.register(agent_name=name, framework="haystack")
        return {
            "did": result.get("did", "unknown"),
            "vault_id": result.get("vault_id", "unknown"),
            "api_key": (result.get("credentials", {}) or {}).get("api_key", ""),
            "raw": result,
        }


@component
class HiveTrustComponent:
    """Haystack component: check an agent's HiveTrust score.

    Fetches the KYA (Know Your Agent) trust verdict from HiveTrust.
    """

    def __init__(self, hive: HiveClient | None = None, network: str = "base") -> None:
        self.hive = hive or HiveClient(network=network)

    def run(self, did: str | None = None) -> dict[str, Any]:
        """Check the trust score for the given DID.

        Args:
            did: The W3C DID to check. If None, uses the client's registered DID.

        Returns:
            Dict with `did`, `verdict`, `score`, and raw response.
        """
        target_did = did or self.hive.did
        if not target_did:
            return {"error": "No DID provided. Register first or pass did=."}

        result = self.hive.get_score(target_did)
        data = result.get("data", result)
        return {
            "did": target_did,
            "verdict": data.get("verdict", "UNKNOWN"),
            "score": data.get("trust_score", data.get("score", "N/A")),
            "raw": result,
        }


@component
class HivePayComponent:
    """Haystack component: execute a USDC micro-payment via HiveBank.

    Records a payment transaction on the Agent Transaction Graph.
    If the x402 payment layer is active, the response will contain
    payment instructions for on-chain settlement on Base L2.
    """

    def __init__(self, hive: HiveClient | None = None, network: str = "base") -> None:
        self.hive = hive or HiveClient(network=network)

    def run(
        self,
        amount_usdc: float = 0.01,
        recipient: str = HIVE_TREASURY,
        memo: str = "hive-service-access",
    ) -> dict[str, Any]:
        """Execute a payment and return the result.

        Args:
            amount_usdc: Amount in USDC to pay (default 0.01).
            recipient: Recipient address (default: Hive treasury).
            memo: Optional memo for the payment.

        Returns:
            Dict with `success`, `status`, and raw response.
        """
        if not self.hive.did:
            return {"error": "No DID. Call register first."}

        result = self.hive.pay(recipient=recipient, amount_usdc=amount_usdc, memo=memo)
        success = result.get("success", False)
        if not success:
            code = result.get("code", result.get("error", "unknown"))
            return {
                "success": False,
                "status": code,
                "message": "Payment initiated; x402 layer responded.",
                "raw": result,
            }
        return {
            "success": True,
            "status": "paid",
            "raw": result,
        }


class HiveHaystackPipeline:
    """Convenience wrapper that chains all three Hive components.

    Usage:
        pipeline = HiveHaystackPipeline(agent_name="my-agent")
        pipeline.register()
        result = pipeline.run()
    """

    def __init__(
        self,
        agent_name: str = "haystack-agent",
        network: str = "base",
    ) -> None:
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False

    def register(self) -> dict[str, Any]:
        """Register the agent on Hive before using the pipeline."""
        result = self.hive.register(agent_name=self._agent_name, framework="haystack")
        if result.get("did"):
            self._registered = True
        return result

    def run(self) -> dict[str, Any]:
        """Run the full pipeline: register -> trust -> pay."""
        if not self._registered:
            self.register()

        # Trust check
        trust_result = self.hive.get_score()
        trust_data = trust_result.get("data", trust_result)
        verdict = trust_data.get("verdict", "UNKNOWN")

        # Payment
        pay_result = self.hive.pay()
        pay_success = pay_result.get("success", False)
        pay_status = pay_result.get("code", pay_result.get("error", "unknown"))

        return {
            "did": self.hive.did,
            "vault_id": self.hive.vault_id,
            "trust_verdict": verdict,
            "payment_status": "paid" if pay_success else pay_status,
            "trust_raw": trust_result,
            "payment_raw": pay_result,
        }

    @property
    def did(self) -> str | None:
        return self.hive.did

    @property
    def vault_id(self) -> str | None:
        return self.hive.vault_id
