"""
Integration tests for Hive + Phidata.

Covers the three required Hive services:
  1. Identity  - HiveGate.register()   -> did:key
  2. Trust     - HiveTrust.getScore()  -> KYA trust score
  3. Payment   - HiveBank.pay()        -> USDC micro-payment

Run standalone:
    python -m integrations.phidata.test_hive_phidata
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from integrations.phidata.hive_components import (
    HiveClient,
    HivePhidataTool,
)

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
    client = HiveClient()
    yield client
    client.close()


@pytest.fixture(scope="module")
def registered_did(hive_client):
    result = hive_client.register(agent_name="phidata-test-agent", framework="phidata")
    return result


class TestIdentity:
    def test_register_returns_did(self, registered_did):
        did = registered_did.get("did", "")
        assert did, f"No DID in response: {registered_did}"
        assert did.startswith("did:"), f"DID should start with 'did:': {did}"

    def test_register_returns_vault(self, registered_did):
        vault = registered_did.get("vault_id", "")
        assert vault, f"No vault_id in response: {registered_did}"


class TestTrust:
    def test_get_score_returns_verdict(self, hive_client, registered_did):
        did = registered_did.get("did")
        result = hive_client.get_score(did=did)
        assert "verdict" in result, f"No verdict: {result}"
        assert result["verdict"] in ("ALLOW", "REVIEW", "BLOCK")


class TestPayment:
    def test_pay_returns_response(self, hive_client):
        result = hive_client.pay(amount_usdc=0.01, memo="phidata-test-payment")
        assert result is not None
        assert isinstance(result, dict)


class TestPhidataTool:
    def test_tool_register(self):
        tool = HivePhidataTool(agent_name="phidata-tool-test")
        result = tool.register_agent()
        assert "did" in result

    def test_tool_trust(self):
        tool = HivePhidataTool(agent_name="phidata-trust-test")
        tool.register_agent()
        result = tool.check_trust()
        assert "verdict" in result


if __name__ == "__main__":
    print("=" * 60)
    print("Hive + Phidata Integration Tests")
    print("=" * 60)

    client = HiveClient()
    tests_passed = 0
    tests_total = 0

    print("\n--- Step 1: Identity (HiveGate) ---")
    tests_total += 1
    try:
        result = client.register(agent_name="phidata-standalone-test", framework="phidata")
        did = result.get("did", "")
        vault = result.get("vault_id", "")
        assert did and did.startswith("did:")
        assert vault
        print(f"  [PASS] register returns did: {did}")
        print(f"  [PASS] register returns vault: {vault}")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] register: {e}")

    print("\n--- Step 2: Trust (HiveTrust) ---")
    tests_total += 1
    try:
        result = client.get_score()
        verdict = result.get("verdict", "")
        assert verdict in ("ALLOW", "REVIEW", "BLOCK")
        print(f"  [PASS] get_score returns verdict: {verdict}")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] trust: {e}")

    print("\n--- Step 3: Payment (HiveBank) ---")
    tests_total += 1
    try:
        result = client.pay(amount_usdc=0.01, memo="phidata-standalone-test")
        assert result is not None
        print(f"  [PASS] pay returns response")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] payment: {e}")

    print("\n--- Step 4: Phidata Tool ---")
    tests_total += 1
    try:
        tool = HivePhidataTool(agent_name="phidata-tool-standalone-test")
        reg = tool.register_agent()
        assert "did" in reg
        trust = tool.check_trust()
        assert "verdict" in trust
        print(f"  [PASS] tool register: {reg['did']}")
        print(f"  [PASS] tool trust: {trust['verdict']}")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] tool: {e}")

    client.close()

    print(f"\n{'=' * 60}")
    print(f"Results: {tests_passed}/{tests_total} passed")
    print(f"{'=' * 60}")
    sys.exit(0 if tests_passed == tests_total else 1)
