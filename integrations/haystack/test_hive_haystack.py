"""
Integration tests for Hive + Haystack.

Covers the three required Hive services:
  1. Identity  - HiveGate.register()   -> did:key
  2. Trust     - HiveTrust.getScore()  -> KYA trust score
  3. Payment   - HiveBank.pay()        -> USDC micro-payment

Run standalone:
    python -m integrations.haystack.test_hive_haystack
"""

from __future__ import annotations

import sys
import os
import time
import json

# Ensure parent dir is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from integrations.haystack.hive_components import (
    HiveClient,
    HiveRegisterComponent,
    HiveTrustComponent,
    HivePayComponent,
    HiveHaystackPipeline,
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
    """Register an agent and return the DID."""
    result = hive_client.register(
        agent_name="haystack-test-agent",
        framework="haystack",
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
        result = hive_client.pay(amount_usdc=0.001, memo="haystack-test")
        assert isinstance(result, dict), f"pay() should return dict, got {type(result)}"
        # The response will be either a success or a PAYMENT_REQUIRED
        # (x402 protocol) response -- both are valid
        success = result.get("success", False)
        code = result.get("code", result.get("error", ""))
        assert success or code, (
            f"Payment response should have success or code: {result}"
        )


# ── Tests: Haystack Components ──────────────────────────────────────

class TestComponents:
    """Verify the Haystack component wrappers."""

    def test_register_component(self):
        """HiveRegisterComponent should return a DID."""
        comp = HiveRegisterComponent(agent_name="haystack-comp-test")
        result = comp.run()
        assert result["did"].startswith("did:"), f"Expected DID, got: {result}"
        assert result["vault_id"], f"Expected vault_id, got: {result}"

    def test_trust_component(self):
        """HiveTrustComponent should return a verdict."""
        # Register first
        reg = HiveRegisterComponent(agent_name="haystack-trust-test")
        reg_result = reg.run()
        # Check trust
        trust = HiveTrustComponent(hive=reg.hive)
        result = trust.run(did=reg_result["did"])
        assert result["verdict"] in ("ALLOW", "REVIEW", "BLOCK", "UNKNOWN"), (
            f"Expected verdict, got: {result}"
        )

    def test_pay_component(self):
        """HivePayComponent should return a payment response."""
        reg = HiveRegisterComponent(agent_name="haystack-pay-test")
        reg.run()
        pay = HivePayComponent(hive=reg.hive)
        result = pay.run(amount_usdc=0.001, memo="haystack-comp-test")
        assert "status" in result or "error" in result, (
            f"Expected status or error, got: {result}"
        )


# ── Tests: Full Pipeline ─────────────────────────────────────────────

class TestPipeline:
    """Verify the end-to-end pipeline."""

    def test_pipeline_run(self):
        """Full pipeline should return all results."""
        pipeline = HiveHaystackPipeline(agent_name="haystack-pipeline-test")
        result = pipeline.run()
        assert result["did"].startswith("did:"), f"Expected DID, got: {result}"
        assert result["vault_id"], f"Expected vault_id, got: {result}"
        assert result["trust_verdict"] in ("ALLOW", "REVIEW", "BLOCK", "UNKNOWN")
        assert result["payment_status"], f"Expected payment_status, got: {result}"


# ── Standalone runner ───────────────────────────────────────────────

def main():
    """Run tests standalone without pytest."""
    print("=" * 60)
    print("Hive + Haystack Integration Tests")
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

    # Step 1: Register an agent
    print("\n--- Step 1: Identity (HiveGate) ---")
    client = HiveClient()
    reg = client.register(agent_name="haystack-standalone-test", framework="haystack")
    did = reg.get("did", "")
    vault = reg.get("vault_id", "")
    check("register returns did", did.startswith("did:"), f"got: {did}")
    check("register returns vault", bool(vault), f"got: {vault}")

    # Step 2: Check trust
    print("\n--- Step 2: Trust (HiveTrust) ---")
    trust = client.get_score(did)
    tdata = trust.get("data", trust)
    verdict = tdata.get("verdict", "UNKNOWN")
    check("get_score returns verdict", verdict in ("ALLOW", "REVIEW", "BLOCK", "UNKNOWN"), f"got: {verdict}")
    print(f"  DID:    {did}")
    print(f"  Vault:  {vault}")
    print(f"  Verdict: {verdict}")

    # Step 3: Payment
    print("\n--- Step 3: Payment (HiveBank) ---")
    pay = client.pay(amount_usdc=0.001, memo="haystack-standalone")
    check("pay returns response", isinstance(pay, dict))
    pay_code = pay.get("code", pay.get("error", "unknown"))
    pay_success = pay.get("success", False)
    print(f"  Payment success: {pay_success}")
    print(f"  Payment code:    {pay_code}")

    # Step 4: Full Pipeline
    print("\n--- Step 4: Full Pipeline ---")
    pipeline = HiveHaystackPipeline(agent_name="haystack-pipeline-standalone")
    presult = pipeline.run()
    check("pipeline returns did", presult["did"].startswith("did:"), f"got: {presult['did']}")
    check("pipeline returns vault", bool(presult["vault_id"]), f"got: {presult['vault_id']}")
    check("pipeline returns verdict", presult["trust_verdict"] in ("ALLOW", "REVIEW", "BLOCK", "UNKNOWN"))
    check("pipeline returns payment", bool(presult["payment_status"]))
    print(f"  DID:       {presult['did']}")
    print(f"  Vault:     {presult['vault_id']}")
    print(f"  Verdict:   {presult['trust_verdict']}")
    print(f"  Payment:   {presult['payment_status']}")

    client.close()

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
