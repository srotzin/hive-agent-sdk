#!/usr/bin/env python3
"""
MetaGPT + Hive Civilization demo.

Shows how to use the Hive integration with MetaGPT-compatible actions.
Run: python examples/metagpt_demo.py
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.metagpt.hive_components import (
    HiveClient,
    HiveMetaGPTAction,
)


def main():
    print("=" * 60)
    print("Hive Civilization x MetaGPT Demo")
    print("=" * 60)

    # Approach 1: Use HiveClient directly
    print("
--- Approach 1: Direct HiveClient ---")

    with HiveClient() as client:
        print("
[1] Registering agent via HiveGate...")
        reg = client.register(agent_name="metagpt-demo-agent", framework="metagpt")
        print(f"    DID:     {reg['did']}")
        print(f"    Vault:   {reg.get('vault_id', 'N/A')}")

        print("
[2] Checking trust via HiveTrust...")
        trust = client.get_score()
        print(f"    Verdict: {trust['verdict']}")
        print(f"    Score:   {trust.get('score', 'N/A')}")

        print("
[3] Executing payment via HiveBank...")
        pay = client.pay(amount_usdc=0.01, memo="metagpt-demo")
        print(f"    Status:  {pay.get('status', 'N/A')}")

    # Approach 2: Use MetaGPT-compatible action
    print("
--- Approach 2: MetaGPT Action Wrapper ---")

    action = HiveMetaGPTAction(agent_name="metagpt-action-demo")

    print("
[1] Registering via action...")
    reg = action.register_agent()
    print(f"    DID: {reg['did']}")

    print("
[2] Checking trust via action...")
    trust = action.check_trust()
    print(f"    Verdict: {trust['verdict']}")

    print("
[3] Making payment via action...")
    pay = action.make_payment(amount=0.01, memo="metagpt-action-demo")
    print(f"    Status: {pay.get('status', 'N/A')}")

    print("
" + "=" * 60)
    print("Demo complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
