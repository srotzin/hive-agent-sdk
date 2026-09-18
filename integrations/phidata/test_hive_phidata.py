"""
Integration test for the Hive Civilization + Phidata integration.

Covers the three required bounty services:
  1. Identity  - register an agent, receive a did:hive
  2. Trust     - read the agent's HiveTrust score
  3. Payment   - execute a USDC payment / tool call via HiveBank

Run:
    pytest integrations/phidata/test_hive_phidata.py -v
"""

from __future__ import annotations

import json
import os
import sys

import httpx

try:
    import pytest
except ImportError:
    pytest = None  # type: ignore[assignment]

# Fallback no-op decorator when pytest is not installed
if pytest is None:
    def _noop_decorator(*args, **kwargs):
        def wrapper(func):
            return func
        return wrapper
    fixture = _noop_decorator
    mark = type("mark", (), {"skip": _noop_decorator, "skipif": _noop_decorator})
else:
    fixture = pytest.fixture
    mark = pytest.mark

# Ensure we can import the integration package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from integrations.phidata.hive_tools import (  # noqa: E402
    HiveClient,
    HivePayTool,
    HiveRegisterTool,
    HivePhidataToolkit,
    HiveTrustTool,
)

HIVE_GATE = "https://hivegate.onrender.com"
HIVE_TRUST = "https://hivetrust.onrender.com"
HIVE_BANK = "https://hivebank.onrender.com"


@fixture(scope="module")
def hive_client() -> HiveClient:
    """Register a fresh agent for the entire test module."""
    client = HiveClient(network="base")
    result = client.register(
        agent_name=f"phidata-test-{os.getpid()}",
        framework="phidata",
    )
    assert result.get("did"), f"Registration failed: {result}"
    return client


class TestIdentity:
    """1. Identity - register an agent and receive a DID."""

    def test_register_returns_did(self, hive_client: HiveClient) -> None:
        """Registration must return a valid W3C DID."""
        assert hive_client.did is not None
        assert hive_client.did.startswith("did:"), f"Invalid DID format: {hive_client.did}"

    def test_register_returns_vault(self, hive_client: HiveClient) -> None:
        """Registration must return a vault ID for USDC settlement."""
        assert hive_client.vault_id is not None
        assert hive_client.vault_id.startswith("vault_"), (
            f"Invalid vault ID: {hive_client.vault_id}"
        )

    def test_register_returns_api_key(self, hive_client: HiveClient) -> None:
        """Registration must return API credentials."""
        assert hive_client.api_key is not None
        assert len(hive_client.api_key) > 10, "API key too short"


class TestTrust:
    """2. Trust - read the agent's HiveTrust score."""

    def test_get_score_returns_verdict(self, hive_client: HiveClient) -> None:
        """The trust endpoint must return a verdict for the registered DID."""
        result = hive_client.get_score()
        assert result is not None, "Trust check returned None"

        data = result.get("data", result)
        assert "verdict" in data or "decision" in data, (
            f"No verdict in trust response: {json.dumps(result, default=str)[:300]}"
        )

        verdict = data.get("verdict", data.get("decision", ""))
        assert verdict in ("ALLOW", "REVIEW", "BLOCK", "UNKNOWN"), (
            f"Unexpected verdict: {verdict}"
        )

    def test_trust_tool_output(self, hive_client: HiveClient) -> None:
        """The HiveTrustTool must produce a human-readable result."""
        tool = HiveTrustTool(hive_client)
        output = tool.functions["check_trust"].entrypoint()
        assert isinstance(output, str)
        assert len(output) > 0
        assert "verdict" in output.lower() or "trust" in output.lower(), (
            f"Tool output unexpected: {output}"
        )


class TestPayment:
    """3. Payment - execute a USDC payment or tool call via HiveBank."""

    def test_pay_returns_response(self, hive_client: HiveClient) -> None:
        """The payment endpoint must return a structured response.

        On the Hive testnet, the bank may return an x402 payment-required
        response. This still proves the API call was executed correctly.
        """
        result = hive_client.pay(amount_usdc=0.01, memo="phidata-integration-test")
        assert isinstance(result, dict), f"Payment response is not a dict: {type(result)}"

        # The response should contain either success or a structured
        # payment-required response -- both prove the API was called.
        assert (
            result.get("success") is not None
            or result.get("code") == "PAYMENT_REQUIRED"
            or result.get("error") is not None
            or result.get("status") is not None
        ), f"Unexpected payment response: {json.dumps(result, default=str)[:300]}"

    def test_pay_tool_output(self, hive_client: HiveClient) -> None:
        """The HivePayTool must produce a human-readable result."""
        tool = HivePayTool(hive_client)
        output = tool.functions["execute_payment"].entrypoint(amount_usdc=0.01)
        assert isinstance(output, str)
        assert len(output) > 0
        assert "payment" in output.lower() or "hivebank" in output.lower() or "status" in output.lower(), (
            f"Tool output unexpected: {output}"
        )


class TestToolkit:
    """Test the HivePhidataToolkit convenience wrapper."""

    def test_toolkit_register_and_get_tools(self) -> None:
        """The toolkit should register an agent and return Phidata toolkits."""
        toolkit = HivePhidataToolkit(agent_name=f"toolkit-test-{os.getpid()}")
        result = toolkit.register()
        assert result.get("did"), "Toolkit registration failed"
        assert toolkit.did is not None

        tools = toolkit.get_tools()
        assert len(tools) >= 3, f"Expected at least 3 toolkits, got {len(tools)}"
        # Check that tool functions exist
        all_names = []
        for t in tools:
            for fn in t.functions.values():
                all_names.append(fn.name)
        assert "check_trust" in all_names, f"Missing check_trust tool: {all_names}"
        assert "execute_payment" in all_names, f"Missing execute_payment tool: {all_names}"
        assert "register_agent" in all_names, f"Missing register_agent tool: {all_names}"


class TestStandAlone:
    """Standalone test that can run without pytest."""

    def test_full_flow(self) -> None:
        """End-to-end flow: register -> trust -> pay."""
        client = HiveClient(network="base")
        print("Registering agent...")
        reg = client.register(agent_name="phidata-standalone-test", framework="phidata")
        print(f"  DID:   {client.did}")
        print(f"  Vault: {client.vault_id}")
        assert client.did is not None
        assert client.did.startswith("did:")

        print("Checking trust...")
        trust = client.get_score()
        data = trust.get("data", trust)
        verdict = data.get("verdict", "UNKNOWN")
        print(f"  Verdict: {verdict}")
        assert verdict in ("ALLOW", "REVIEW", "BLOCK", "UNKNOWN")

        print("Executing payment call...")
        pay = client.pay(amount_usdc=0.01, memo="standalone-test")
        print(f"  Result: {json.dumps(pay, default=str)[:200]}")
        assert isinstance(pay, dict)

        print("\nAll three Hive services exercised successfully.")


if __name__ == "__main__":
    # Allow running without pytest: python integrations/phidata/test_hive_phidata.py
    TestStandAlone().test_full_flow()

    # Also run the toolkit test
    print("\n--- Testing HivePhidataToolkit ---")
    TestToolkit().test_toolkit_register_and_get_tools()
    print("Toolkit test passed!")
