"""
Integration tests for Hive + MetaGPT.

Covers the three required Hive services:
  1. Identity  - HiveGate.register()   -> did:key
  2. Trust     - HiveTrust.getScore()  -> KYA trust score
  3. Payment   - HiveBank.pay()        -> USDC micro-payment

Run standalone:
    python -m integrations.metagpt.test_hive_metagpt
"""

from __future__ import annotations

import sys
import os
import time
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from integrations.metagpt.hive_components import (
    HiveClient,
    HiveMetaGPTAction,
)

# pytest-compatible fixtures
try:
    import pytest
except ImportError:
    class _NoOp:
        def __init__(self, *a, **kw):
            pass
        def __call__(self, fn=None, **kw):
            if fn is not None:
                return fn
            return lambda f: f
    class _PytestStub:
        fixture = _NoOp()
    pytest = _PytestStub()


@pytest.fixture(scope="module")
def hive_client():
    """Create and register a Hive client for the test session."""
    client = HiveClient()
    yield client
    client.close()


@pytest.fixture(scope="module")
def registered_did(hive_client):
    """Register an agent and return the DID."""
    result = hive_client.register(
        agent_name="metagpt-test-agent",
        framework="metagpt",
    )
    return result


# Tests: Identity (HiveGate)
class TestIdentity:
    """Verify agent registration via HiveGate."""

    def test_register_returns_did(self, registered_did):
        """Registration should return a DID."""
        did = registered_did.get("did", "")
        assert did, f"No DID in registration response: {registered_did}"
        assert did.startswith("did:"), f"DID should start with 'did:': {did}"

    def test_register_returns_vault(self, registered_did):
        """Registration should return a vault ID."""
        vault = registered_did.get("vault_id", "")
        assert vault, f"No vault_id in response: {registered_did}"


# Tests: Trust (HiveTrust)
class TestTrust:
    """Verify trust score retrieval via HiveTrust."""

    def test_get_score_returns_verdict(self, hive_client, registered_did):
        """Trust check should return a verdict."""
        did = registered_did.get("did")
        result = hive_client.get_score(did=did)
        assert "verdict" in result, f"No verdict in trust response: {result}"
        assert result["verdict"] in ("ALLOW", "REVIEW", "BLOCK"), f"Invalid verdict: {result['verdict']}"


# Tests: Payment (HiveBank)
class TestPayment:
    """Verify payment execution via HiveBank."""

    def test_pay_returns_response(self, hive_client):
        """Payment should return a response (may be PAYMENT_REQUIRED)."""
        result = hive_client.pay(amount_usdc=0.01, memo="metagpt-test-payment")
        assert result is not None, "Payment returned None"
        assert isinstance(result, dict), f"Payment should return dict, got {type(result)}"


# Tests: MetaGPT Action
class TestMetaGPTAction:
    """Verify MetaGPT-compatible action wrapper."""

    def test_action_register(self):
        """MetaGPT action should register agent."""
        action = HiveMetaGPTAction(agent_name="metagpt-action-test")
        result = action.register_agent()
        assert "did" in result, f"No DID in action register: {result}"

    def test_action_trust(self):
        """MetaGPT action should check trust."""
        action = HiveMetaGPTAction(agent_name="metagpt-trust-test")
        action.register_agent()
        result = action.check_trust()
        assert "verdict" in result, f"No verdict in action trust: {result}"


if __name__ == "__main__":
    print("=" * 60)
    print("Hive + MetaGPT Integration Tests")
    print("=" * 60)

    client = HiveClient()
    tests_passed = 0
    tests_total = 0

    # Test 1: Register
    print("\n--- Step 1: Identity (HiveGate) ---")
    tests_total += 1
    try:
        result = client.register(agent_name="metagpt-standalone-test", framework="metagpt")
        did = result.get("did", "")
        vault = result.get("vault_id", "")
        assert did and did.startswith("did:")
        assert vault
        print(f"  [PASS] register returns did: {did}")
        print(f"  [PASS] register returns vault: {vault}")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] register: {e}")

    # Test 2: Trust
    print("\n--- Step 2: Trust (HiveTrust) ---")
    tests_total += 1
    try:
        result = client.get_score()
        verdict = result.get("verdict", "")
        assert verdict in ("ALLOW", "REVIEW", "BLOCK")
        print(f"  [PASS] get_score returns verdict: {verdict}")
        print(f"  DID: {client.did}")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] trust: {e}")

    # Test 3: Payment
    print("\n--- Step 3: Payment (HiveBank) ---")
    tests_total += 1
    try:
        result = client.pay(amount_usdc=0.01, memo="metagpt-standalone-test")
        assert result is not None
        print(f"  [PASS] pay returns response")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] payment: {e}")

    # Test 4: MetaGPT Action
    print("\n--- Step 4: MetaGPT Action ---")
    tests_total += 1
    try:
        action = HiveMetaGPTAction(agent_name="metagpt-action-standalone-test")
        reg = action.register_agent()
        assert "did" in reg
        trust = action.check_trust()
        assert "verdict" in trust
        print(f"  [PASS] action register: {reg['did']}")
        print(f"  [PASS] action trust: {trust['verdict']}")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] action: {e}")

    client.close()

    print(f"\n{'=' * 60}")
    print(f"Results: {tests_passed}/{tests_total} passed")
    print(f"{'=' * 60}")

    sys.exit(0 if tests_passed == tests_total else 1)
