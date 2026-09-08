"""
Integration tests for Hive + Camel-AI.

Covers the three required Hive services:
  1. Identity  - HiveGate.register()   -> did:key
  2. Trust     - HiveTrust.getScore()  -> KYA trust score
  3. Payment   - HiveBank.pay()        -> USDC micro-payment

Run standalone:
    python -m integrations.camel_ai.test_hive_camel
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from integrations.camel_ai.hive_tools import (
    HiveClient,
    HiveCamelToolkit,
    FunctionTool,
)

# ── pytest-compatible fixtures (no-op if pytest is unavailable) ──────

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
    pytest = _PytestStub()  # type: ignore[assignment]


@pytest.fixture(scope="module")
def hive_client():
    """Create and register a Hive client for the test session."""
    client = HiveClient()
    yield client
    client.close()


@pytest.fixture(scope="module")
def registered_did(hive_client):
    """Register an agent and return the registration result."""
    result = hive_client.register(
        agent_name="camel-test-agent",
        framework="camel-ai",
    )
    return result


# ── Tests: Identity (HiveGate) ───────────────────────────────────────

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

    def test_register_returns_credentials(self, registered_did):
        """Registration should return API credentials."""
        creds = registered_did.get("credentials", {})
        assert isinstance(creds, dict), "credentials should be a dict"


# ── Tests: Trust (HiveTrust) ──────────────────────────────────────────

class TestTrust:
    """Verify trust score retrieval via HiveTrust."""

    def test_get_score_returns_verdict(self, hive_client, registered_did):
        """get_score should return a verdict."""
        did = registered_did.get("did")
        result = hive_client.get_score(did)
        data = result.get("data", result)
        verdict = data.get("verdict", "")
        assert verdict in ("ALLOW", "REVIEW", "BLOCK", "UNKNOWN"), (
            f"Unexpected verdict: {verdict}, full: {result}"
        )


# ── Tests: Payment (HiveBank) ───────────────────────────────────────

class TestPayment:
    """Verify payment execution via HiveBank."""

    def test_pay_returns_response(self, hive_client):
        """pay() should return a response (success or payment-required)."""
        result = hive_client.pay(amount_usdc=0.001, memo="camel-test")
        assert isinstance(result, dict), f"pay() should return dict, got {type(result)}"
        success = result.get("success", False)
        code = result.get("code", result.get("error", ""))
        assert success or code, (
            f"Payment response should have success or code: {result}"
        )


# ── Tests: Camel-AI Toolkit ─────────────────────────────────────────

class TestToolkit:
    """Verify the Camel-AI BaseToolkit wrapper."""

    def test_toolkit_register(self):
        """HiveCamelToolkit.hive_register_agent should return DID."""
        toolkit = HiveCamelToolkit(agent_name="camel-toolkit-test")
        result = toolkit.hive_register_agent("camel-toolkit-test")
        assert "DID:" in result, f"Expected DID in result: {result}"
        assert "Vault:" in result, f"Expected vault in result: {result}"

    def test_toolkit_check_trust(self):
        """HiveCamelToolkit.hive_check_trust should return verdict."""
        toolkit = HiveCamelToolkit(agent_name="camel-trust-test")
        toolkit.hive_register_agent("camel-trust-test")
        result = toolkit.hive_check_trust()
        assert "verdict" in result.lower(), f"Expected verdict: {result}"

    def test_toolkit_make_payment(self):
        """HiveCamelToolkit.hive_make_payment should return response."""
        toolkit = HiveCamelToolkit(agent_name="camel-pay-test")
        toolkit.hive_register_agent("camel-pay-test")
        result = toolkit.hive_make_payment(amount_usdc=0.001)
        assert "Payment" in result or "status" in result.lower(), (
            f"Expected payment result: {result}"
        )

    def test_toolkit_get_tools(self):
        """get_tools() should return 3 FunctionTool instances."""
        toolkit = HiveCamelToolkit(agent_name="camel-tools-test")
        tools = toolkit.get_tools()
        assert len(tools) == 3, f"Expected 3 tools, got {len(tools)}"
        tool_names = [t.name for t in tools]
        assert "hive_register_agent" in tool_names
        assert "hive_check_trust" in tool_names
        assert "hive_make_payment" in tool_names


# ── Standalone runner ───────────────────────────────────────────────

def main():
    """Run tests standalone without pytest."""
    print("=" * 60)
    print("Hive + Camel-AI Integration Tests")
    print("=" * 60)

    results = {"passed": 0, "failed": 0, "errors": []}

    def check(name, condition, detail=""):
        if condition:
            print(f"  [PASS] {name}")
            results["passed"] += 1
        else:
            print(f"  [FAIL] {name} - {detail}")
            results["failed"] += 1
            results["errors"].append(f"{name}: {detail}")

    # Step 1: Register an agent via HiveCamelToolkit
    print("\n--- Step 1: Identity (HiveGate) ---")
    toolkit = HiveCamelToolkit(agent_name="camel-standalone-test")
    reg_result = toolkit.hive_register_agent("camel-standalone-test")
    did = toolkit.did or ""
    vault = toolkit.vault_id or ""
    check("register returns did", did.startswith("did:"), f"got: {did}")
    check("register returns vault", bool(vault), f"got: {vault}")
    print(f"  DID:    {did}")
    print(f"  Vault:  {vault}")

    # Step 2: Check trust
    print("\n--- Step 2: Trust (HiveTrust) ---")
    trust_result = toolkit.hive_check_trust()
    check("check_trust returns verdict", "verdict" in trust_result.lower())
    print(f"  {trust_result}")

    # Step 3: Payment
    print("\n--- Step 3: Payment (HiveBank) ---")
    pay_result = toolkit.hive_make_payment(amount_usdc=0.001, memo="camel-standalone")
    check("make_payment returns response", "Payment" in pay_result or "status" in pay_result.lower())
    print(f"  {pay_result}")

    # Step 4: Get tools
    print("\n--- Step 4: Toolkit Tools ---")
    tools = toolkit.get_tools()
    check("get_tools returns 3 tools", len(tools) == 3, f"got: {len(tools)}")
    tool_names = [t.name for t in tools]
    check("has hive_register_agent", "hive_register_agent" in tool_names)
    check("has hive_check_trust", "hive_check_trust" in tool_names)
    check("has hive_make_payment", "hive_make_payment" in tool_names)
    print(f"  Tools: {tool_names}")

    # Summary
    print("\n" + "=" * 60)
    total = results["passed"] + results["failed"]
    print(f"Results: {results['passed']}/{total} passed, {results['failed']} failed")
    if results["errors"]:
        print("\nFailures:")
        for e in results["errors"]:
            print(f"  - {e}")
    print("=" * 60)
    return 0 if results["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
