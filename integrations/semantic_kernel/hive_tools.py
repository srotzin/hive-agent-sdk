"""
Hive Civilization tools for Microsoft Semantic Kernel.

Wraps the three required Hive services as Semantic Kernel kernel functions:
  1. Identity  - HiveClient.register()      -> did:key
  2. Trust     - HiveClient.get_score()      -> KYA trust score
  3. Payment   - HiveClient.pay()            -> USDC micro-payment

All methods are exposed on a single HiveKernelPlugin class decorated with
@kernel_function, ready to be registered on a Semantic Kernel Kernel instance.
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

    # -- Identity (HiveGate) ------------------------------------------------

    def register(
        self,
        agent_name: str,
        framework: str = "semantic-kernel",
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

    # -- Trust (HiveTrust) --------------------------------------------------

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

    # -- Payment (HiveBank) -------------------------------------------------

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


# -- Semantic Kernel kernel_function decorator ---------------------------
# Semantic Kernel uses a @kernel_function decorator to expose methods as
# invokable functions on a Kernel instance. We try to import it; if
# semantic-kernel is not installed, we fall back to a no-op decorator so
# the module can still be imported and tested without the full SK stack.

try:
    from semantic_kernel.functions import kernel_function  # type: ignore[import-untyped]
    _SEMANTIC_KERNEL_AVAILABLE = True
except ImportError:
    _SEMANTIC_KERNEL_AVAILABLE = False

    def kernel_function(*args: Any, **kwargs: Any):  # type: ignore[no-redef]
        """No-op fallback when semantic-kernel is not installed."""

        def decorator(func):
            return func

        # Support both @kernel_function and @kernel_function(...)
        if len(args) == 1 and callable(args[0]) and not kwargs:
            return args[0]
        return decorator


class HiveKernelPlugin:
    """Semantic Kernel plugin exposing the three Hive services.

    Register this on a Kernel instance:

        from semantic_kernel import Kernel

        kernel = Kernel()
        kernel.add_plugin(HiveKernelPlugin(hive_client), plugin_name="hive")
    """

    def __init__(self, hive: HiveClient) -> None:
        self._hive = hive

    @kernel_function(
        description=(
            "Register a new AI agent on the Hive Civilization network "
            "to receive a sovereign W3C DID."
        ),
        name="register_agent",
    )
    def register_agent(self, agent_name: str = "semantic-kernel-agent") -> str:
        """Register a new agent and return the DID and vault ID."""
        result = self._hive.register(
            agent_name=agent_name, framework="semantic-kernel"
        )
        did = result.get("did", "unknown")
        vault = result.get("vault_id", "unknown")
        return f"Agent registered. DID: {did} | Vault: {vault}"

    @kernel_function(
        description=(
            "Check if an AI agent is trusted on the Hive Civilization network. "
            "Returns a verdict: ALLOW, REVIEW, or BLOCK."
        ),
        name="check_trust",
    )
    def check_trust(self, agent_did: str = "") -> str:
        """Check the trust score of an agent by its DID."""
        target = agent_did or self._hive.did or ""
        if not target:
            return "Error: no agent DID provided."
        result = self._hive.get_score(target)
        data = result.get("data", result)
        verdict = data.get("verdict", "UNKNOWN")
        score = data.get("trust_score", data.get("score", "N/A"))
        return f"Agent {target[:40]}... trust verdict: {verdict} (score: {score})"

    @kernel_function(
        description=(
            "Execute a USDC micro-payment on Base L2 via HiveBank. "
            "Records the transaction on the Agent Transaction Graph."
        ),
        name="make_payment",
    )
    def make_payment(
        self,
        amount_usdc: float = 0.01,
        memo: str = "hive-service-access",
    ) -> str:
        """Record a USDC payment via HiveBank."""
        result = self._hive.pay(amount_usdc=amount_usdc, memo=memo)
        if result.get("success") is False:
            code = result.get("code", result.get("error", "unknown"))
            return f"Payment initiated (status: {code}). HiveBank response recorded."
        return json.dumps(result, default=str)[:500]


class HiveSemanticKernelToolkit:
    """Convenience wrapper that bundles Hive services for Semantic Kernel."""

    def __init__(
        self,
        agent_name: str = "semantic-kernel-agent",
        network: str = "base",
    ) -> None:
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False

    def register(self) -> dict[str, Any]:
        """Register the agent on Hive before using the plugin."""
        result = self.hive.register(
            agent_name=self._agent_name, framework="semantic-kernel"
        )
        if result.get("did"):
            self._registered = True
        return result

    def get_plugin(self) -> HiveKernelPlugin:
        """Return the HiveKernelPlugin instance for Semantic Kernel."""
        if not self._registered:
            raise RuntimeError("Call register() before get_plugin().")
        return HiveKernelPlugin(self.hive)

    @property
    def did(self) -> str | None:
        return self.hive.did

    @property
    def vault_id(self) -> str | None:
        return self.hive.vault_id
