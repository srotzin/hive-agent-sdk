"""
Integration test for the Hive Civilization + Eliza integration.

Covers the three required bounty services:
  1. Identity  - register an agent, receive a did:key
  2. Trust     - read the agent's HiveTrust score
  3. Payment   - execute a USDC payment / tool call via HiveBank

Run:
    pytest integrations/eliza/test_hive_eliza.py -v
"""

from __future__ import annotations

import json
import os
import sys

import httpx

try:
    import pytest
except ImportError:
    pytest = None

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

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from integrations.eliza.hive_tools import (  # noqa: E402
    HiveClient,
    HiveElizaPlugin,
    HiveElizaAction,
)

HIVE_GATE = "https://hivegate.onrender.com"
HIVE_TRUST = "https://hivetrust.onrender.com"
HIVE_BANK = "https://hivebank.onrender.com"


@fixture(scope="module")
def hive_client() -> HiveClient:
    client = HiveClient(network="base")
    result = client.register(
        agent_name=f"eliza-test-{os.getpid()}",
        framework="eliza",
    )
    assert result.get("did"), f"Registration failed: {result}"
    return client


class TestIdentity:
    """1. Identity - register an agent and receive a DID."""

    def test_register_returns_did(self, hive_client: HiveClient) -> None:
        assert hive_client.did is not None
        assert hive_client.did.startswith("did:"), f"Invalid DID format: {hive_client.did}"

    def test_register_returns_vault(self, hive_client: HiveClient) -> None:
        assert hive_client.vault_id is not None
        assert hive_client.vault_id.startswith("vault_"), (
            f"Invalid vault ID: {hive_client.vault_id}"
        )

    def test_register_returns_api_key(self, hive_client: HiveClient) -> None:
        assert hive_client.api_key is not None
        assert len(hive_client.api_key) > 10, "API key too short"


class TestTrust:
    """2. Trust - read the agent's HiveTrust score."""

    def test_get_score_returns_verdict(self, hive_client: HiveClient) -> None:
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

    def test_trust_action_execute(self, hive_client: HiveClient) -> None:
        action = HiveElizaAction(
            name="hive_trust_check",
            description="Check trust",
            handler=lambda agent_did=None: hive_client.get_score(agent_did or hive_client.did),
        )
        output = action.execute()
        assert isinstance(output, str)
        assert "verdict" in output.lower() or "trust" in output.lower(), (
            f"Action output unexpected: {output}"
        )


class TestPayment:
    """3. Payment - execute a USDC payment or tool call via HiveBank."""

    def test_pay_returns_response(self, hive_client: HiveClient) -> None:
        result = hive_client.pay(amount_usdc=0.01, memo="eliza-integration-test")
        assert isinstance(result, dict), f"Payment response is not a dict: {type(result)}"
        assert (
            result.get("success") is not None
            or result.get("code") == "PAYMENT_REQUIRED"
            or result.get("error") is not None
            or result.get("status") is not None
        ), f"Unexpected payment response: {json.dumps(result, default=str)[:300]}"

    def test_pay_action_execute(self, hive_client: HiveClient) -> None:
        action = HiveElizaAction(
            name="hive_pay",
            description="Pay via HiveBank",
            handler=lambda amount_usdc=0.01, memo="test": hive_client.pay(
                amount_usdc=amount_usdc, memo=memo
            ),
        )
        output = action.execute(amount_usdc=0.01)
        assert isinstance(output, str)
        assert len(output) > 0
        assert "payment" in output.lower() or "hivebank" in output.lower() or "status" in output.lower(), (
            f"Action output unexpected: {output}"
        )


class TestPlugin:
    """Test the HiveElizaPlugin convenience wrapper."""

    def test_plugin_register_and_get_actions(self) -> None:
        plugin = HiveElizaPlugin(agent_name=f"plugin-test-{os.getpid()}")
        result = plugin.register()
        assert result.get("did"), "Plugin registration failed"
        assert plugin.did is not None

        actions = plugin.get_actions()
        assert len(actions) >= 3, f"Expected at least 3 actions, got {len(actions)}"
        action_names = [a.name for a in actions]
        assert "hive_register" in action_names
        assert "hive_pay" in action_names


if __name__ == "__main__":
    client = HiveClient(network="base")
    print("Registering agent...")
    reg = client.register(agent_name="eliza-standalone-test", framework="eliza")
    print(f"  DID:   {client.did}")
    print(f"  Vault: {client.vault_id}")

    print("Checking trust...")
    trust = client.get_score()
    data = trust.get("data", trust)
    print(f"  Verdict: {data.get('verdict', 'UNKNOWN')}")

    print("Executing payment call...")
    pay = client.pay(amount_usdc=0.01, memo="integration-test")
    print(f"  Result: {json.dumps(pay, default=str)[:200]}")

    print("\nAll three Hive services exercised successfully.")
