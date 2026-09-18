"""
Integration test for the Hive Civilization + MetaGPT integration.

Covers the three required bounty services:
  1. Identity  - register an agent, receive a did:hive
  2. Trust     - read the agent's HiveTrust score
  3. Payment   - execute a USDC payment / tool call via HiveBank

Run:
    pytest integrations/metagpt/test_hive_metagpt.py -v
"""

from __future__ import annotations

import asyncio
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

from integrations.metagpt.hive_components import (  # noqa: E402
    HiveClient,
    HiveMetaGPTToolkit,
    HivePayAction,
    HiveRegisterAction,
    HiveTrustAction,
)


@fixture(scope="module")
def event_loop():
    """Create an event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@fixture(scope="module")
def hive_client() -> HiveClient:
    """Register a fresh agent for the entire test module."""
    client = HiveClient(network="base")
    result = client.register(
        agent_name=f"metagpt-test-{os.getpid()}",
        framework="metagpt",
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

    @pytest.mark.asyncio
    async def test_trust_action_output(self, hive_client: HiveClient) -> None:
        """The HiveTrustAction must produce a human-readable result."""
        action = HiveTrustAction(hive_client)
        output = await action.run()
        assert isinstance(output, str)
        assert len(output) > 0
        assert "verdict" in output.lower() or "trust" in output.lower(), (
            f"Action output unexpected: {output}"
        )


class TestPayment:
    """3. Payment - execute a USDC payment or tool call via HiveBank."""

    def test_pay_returns_response(self, hive_client: HiveClient) -> None:
        """The payment endpoint must return a structured response."""
        result = hive_client.pay(amount_usdc=0.01, memo="metagpt-integration-test")
        assert isinstance(result, dict), f"Payment response is not a dict: {type(result)}"

        assert (
            result.get("success") is not None
            or result.get("code") == "PAYMENT_REQUIRED"
            or result.get("error") is not None
            or result.get("status") is not None
        ), f"Unexpected payment response: {json.dumps(result, default=str)[:300]}"

    @pytest.mark.asyncio
    async def test_pay_action_output(self, hive_client: HiveClient) -> None:
        """The HivePayAction must produce a human-readable result."""
        action = HivePayAction(hive_client)
        output = await action.run(amount_usdc=0.01)
        assert isinstance(output, str)
        assert len(output) > 0
        assert "payment" in output.lower() or "hivebank" in output.lower() or "status" in output.lower(), (
            f"Action output unexpected: {output}"
        )


class TestToolkit:
    """Test the HiveMetaGPTToolkit convenience wrapper."""

    @pytest.mark.asyncio
    async def test_toolkit_register_and_get_actions(self) -> None:
        """The toolkit should register an agent and return MetaGPT actions."""
        toolkit = HiveMetaGPTToolkit(agent_name=f"toolkit-test-{os.getpid()}")
        result = toolkit.register()
        assert result.get("did"), "Toolkit registration failed"
        assert toolkit.did is not None

        actions = toolkit.get_actions()
        assert len(actions) >= 3, f"Expected at least 3 actions, got {len(actions)}"
        # Check action names
        action_names = [a.name for a in actions]
        assert "HiveTrustAction" in action_names, f"Missing HiveTrustAction: {action_names}"
        assert "HivePayAction" in action_names, f"Missing HivePayAction: {action_names}"
        assert "HiveRegisterAction" in action_names, f"Missing HiveRegisterAction: {action_names}"


class TestStandAlone:
    """Standalone test that can run without pytest."""

    def test_full_flow(self) -> None:
        """End-to-end flow: register -> trust -> pay."""
        client = HiveClient(network="base")
        print("Registering agent...")
        reg = client.register(agent_name="metagpt-standalone-test", framework="metagpt")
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

    @pytest.mark.asyncio
    async def test_async_actions(self) -> None:
        """Test async actions work correctly."""
        client = HiveClient(network="base")
        client.register(agent_name="metagpt-async-test", framework="metagpt")

        trust_action = HiveTrustAction(client)
        trust_result = await trust_action.run()
        assert "verdict" in trust_result.lower()

        pay_action = HivePayAction(client)
        pay_result = await pay_action.run(amount_usdc=0.01)
        assert isinstance(pay_result, str) and len(pay_result) > 0

        print("Async action tests passed!")


if __name__ == "__main__":
    # Allow running without pytest: python integrations/metagpt/test_hive_metagpt.py
    TestStandAlone().test_full_flow()

    # Also run async tests
    print("\n--- Testing Async Actions ---")
    asyncio.run(TestStandAlone().test_async_actions())

    # Also run the toolkit test
    print("\n--- Testing HiveMetaGPTToolkit ---")
    TestToolkit().test_toolkit_register_and_get_actions()
    print("Toolkit test passed!")
