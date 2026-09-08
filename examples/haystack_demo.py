#!/usr/bin/env python3
"""
Haystack + Hive Civilization demo.

Shows how to use the Hive integration with Haystack components.
Run: python examples/haystack_demo.py
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.haystack import (
    HiveClient,
    HiveRegisterComponent,
    HiveTrustComponent,
    HivePayComponent,
    HiveHaystackPipeline,
)


def main():
    print("=" * 60)
    print("Hive Civilization x Haystack Demo")
    print("=" * 60)

    # ── Approach 1: Use individual components ──────────────────
    print("\n--- Approach 1: Individual Components ---")

    # Step 1: Register an agent
    print("\n[1] Registering agent via HiveGate...")
    reg = HiveRegisterComponent(agent_name="haystack-demo-agent")
    reg_result = reg.run()
    print(f"    DID:     {reg_result['did']}")
    print(f"    Vault:   {reg_result['vault_id']}")

    # Step 2: Check trust
    print("\n[2] Checking trust via HiveTrust...")
    trust = HiveTrustComponent(hive=reg.hive)
    trust_result = trust.run()
    print(f"    DID:     {trust_result['did']}")
    print(f"    Verdict: {trust_result['verdict']}")
    print(f"    Score:   {trust_result['score']}")

    # Step 3: Execute payment
    print("\n[3] Executing payment via HiveBank...")
    pay = HivePayComponent(hive=reg.hive)
    pay_result = pay.run(amount_usdc=0.001, memo="haystack-demo")
    print(f"    Success: {pay_result.get('success', False)}")
    print(f"    Status:  {pay_result.get('status', 'unknown')}")

    # ── Approach 2: Use the pipeline ────────────────────────────
    print("\n--- Approach 2: Full Pipeline ---")
    print("\n[4] Running HiveHaystackPipeline...")
    pipeline = HiveHaystackPipeline(agent_name="haystack-pipeline-demo")
    result = pipeline.run()
    print(f"    DID:       {result['did']}")
    print(f"    Vault:     {result['vault_id']}")
    print(f"    Verdict:   {result['trust_verdict']}")
    print(f"    Payment:   {result['payment_status']}")

    print("\n" + "=" * 60)
    print("Demo complete. All three Hive services exercised successfully.")
    print("=" * 60)


if __name__ == "__main__":
    main()
