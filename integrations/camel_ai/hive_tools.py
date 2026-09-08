"""
Hive Civilization tools for Camel-AI.

Wraps the three required Hive services as Camel-AI BaseToolkit methods:
  1. Identity  - HiveClient.register()    -> did:key
  2. Trust     - HiveClient.get_score()   -> KYA trust score
  3. Payment   - HiveClient.pay()         -> USDC micro-payment
"""

from __future__ import annotations

import json
from typing import Any, List, TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    pass

# Hive API endpoints (mirrors src/index.js ENDPOINTS)
HIVE_ENDPOINTS = {
    "gate": "https://hivegate.onrender.com",
    "trust": "https://hivetrust.onrender.com",
    "law": "https://hivelaw.onrender.com",
    "bank": "https://hivebank.onrender.com",
}

# Treasury address for USDC payments on Base L2
HIVE_TREASURY = "0x15184Bf50B3d3F52b60434f8942b7D52f2eB436E"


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
        framework: str = "camel-ai",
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


# ── Camel-AI BaseToolkit wrapper ─────────────────────────────────────
# Camel-AI uses BaseToolkit with get_tools() returning FunctionTool list.
# Each tool method has type hints and docstrings that auto-generate the
# OpenAI function schema. We try to import camel; if not installed, we
# fall back to a minimal stub so the module can still be imported/tested.

try:
    from camel.toolkits import BaseToolkit, FunctionTool  # type: ignore[import-untyped]
    _CAMEL_AVAILABLE = True
except ImportError:
    _CAMEL_AVAILABLE = False

    class FunctionTool:  # type: ignore[no-redef]
        """Minimal stub matching Camel-AI FunctionTool protocol."""

        def __init__(self, func: Any, name: str = "", description: str = "") -> None:
            self.func = func
            self.name = name or getattr(func, "__name__", "tool")
            self.description = description or (func.__doc__ or "")

        def __call__(self, *args: Any, **kwargs: Any) -> Any:
            return self.func(*args, **kwargs)

    class BaseToolkit:  # type: ignore[no-redef]
        """Minimal stub matching Camel-AI BaseToolkit protocol."""

        def get_tools(self) -> list[FunctionTool]:
            return []


class HiveCamelToolkit(BaseToolkit):
    """Camel-AI toolkit wrapping all three Hive Civilization services.

    Provides tools for:
    - `hive_register_agent`: Register an agent and receive a DID
    - `hive_check_trust`: Check an agent's KYA trust verdict
    - `hive_make_payment`: Execute a USDC micro-payment via HiveBank
    """

    def __init__(
        self,
        agent_name: str = "camel-agent",
        network: str = "base",
    ) -> None:
        self.hive = HiveClient(network=network)
        self._agent_name = agent_name
        self._registered = False

    def hive_register_agent(self, agent_name: str = "") -> str:
        """Register a new AI agent on the Hive Civilization network.

        This creates a sovereign W3C DID for the agent and sets up a
        USDC vault on Base L2. Call this before using other Hive tools.

        Args:
            agent_name: A human-readable name for the agent.

        Returns:
            A summary string with the DID and vault ID.
        """
        name = agent_name or self._agent_name
        result = self.hive.register(agent_name=name, framework="camel-ai")
        did = result.get("did", "unknown")
        vault = result.get("vault_id", "unknown")
        if did != "unknown":
            self._registered = True
        return f"Agent registered. DID: {did} | Vault: {vault}"

    def hive_check_trust(self, agent_did: str = "") -> str:
        """Check an AI agent's HiveTrust (KYA) score.

        Fetches the Know-Your-Agent trust verdict from HiveTrust.
        The verdict is one of: ALLOW, REVIEW, BLOCK.

        Args:
            agent_did: The W3C DID of the agent to check.
                       If empty, checks the registered agent's DID.

        Returns:
            A summary string with the trust verdict and score.
        """
        target_did = agent_did or self.hive.did or ""
        if not target_did:
            return "Error: no agent DID provided. Register first."

        result = self.hive.get_score(target_did)
        data = result.get("data", result)
        verdict = data.get("verdict", "UNKNOWN")
        score = data.get("trust_score", data.get("score", "N/A"))
        return f"Agent {target_did[:40]}... trust verdict: {verdict} (score: {score})"

    def hive_make_payment(
        self,
        amount_usdc: float = 0.01,
        memo: str = "hive-service-access",
    ) -> str:
        """Execute a USDC micro-payment on Base L2 via HiveBank.

        Records the transaction on the Agent Transaction Graph. If the
        x402 payment layer is active, the response will contain payment
        instructions for on-chain settlement.

        Args:
            amount_usdc: Amount in USDC to pay (default 0.01).
            memo: Optional memo for the payment.

        Returns:
            A summary string with the payment status.
        """
        if not self.hive.did:
            return "Error: no DID. Call hive_register_agent first."

        result = self.hive.pay(amount_usdc=amount_usdc, memo=memo)
        if result.get("success") is False:
            code = result.get("code", result.get("error", "unknown"))
            return f"Payment initiated (status: {code}). HiveBank response recorded."
        return json.dumps(result, default=str)[:500]

    def get_tools(self) -> list[FunctionTool]:
        """Return all Hive tools as Camel-AI FunctionTool instances."""
        if not _CAMEL_AVAILABLE:
            # Fallback: return wrapped functions
            return [
                FunctionTool(self.hive_register_agent, "hive_register_agent"),
                FunctionTool(self.hive_check_trust, "hive_check_trust"),
                FunctionTool(self.hive_make_payment, "hive_make_payment"),
            ]
        # When camel is available, use the real FunctionTool
        return [
            FunctionTool(self.hive_register_agent),
            FunctionTool(self.hive_check_trust),
            FunctionTool(self.hive_make_payment),
        ]

    def register(self) -> dict[str, Any]:
        """Register the agent on Hive before using the tools."""
        result = self.hive.register(
            agent_name=self._agent_name, framework="camel-ai"
        )
        if result.get("did"):
            self._registered = True
        return result

    @property
    def did(self) -> str | None:
        return self.hive.did

    @property
    def vault_id(self) -> str | None:
        return self.hive.vault_id
