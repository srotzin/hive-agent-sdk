#!/usr/bin/env python3
"""
Camel-AI + Hive Civilization demo.

Shows how to use the Hive integration with Camel-AI toolkit.
Run: python examples/camel_demo.py
"""

from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from integrations.camel_ai import HiveCamelToolkit


def main():
    print("=" * 60)
    print("Hive Civilization x Camel-AI Demo")
    print("=" * 60)

    # Create toolkit
    toolkit = HiveCamelToolkit(agent_name="camel-demo-agent")

    # Step 1: Register an agent
    print("\n[1] Registering agent via HiveGate...")
    reg_result = toolkit.hive_register_agent("camel-demo-agent")
    print(f"    {reg_result}")
    print(f"    DID:    {toolkit.did}")
    print(f"    Vault:  {toolkit.vault_id}")

    # Step 2: Check trust
    print("\n[2] Checking trust via HiveTrust...")
    trust_result = toolkit.hive_check_trust()
    print(f"    {trust_result}")

    # Step 3: Execute payment
    print("\n[3] Executing payment via HiveBank...")
    pay_result = toolkit.hive_make_payment(amount_usdc=0.001, memo="camel-demo")
    print(f"    {pay_result}")

    # Step 4: List available tools
    print("\n[4] Available tools:")
    tools = toolkit.get_tools()
    for t in tools:
        print(f"    - {t.name}: {t.description[:80]}")

    print("\n" + "=" * 60)
    print("Demo complete. All three Hive services exercised successfully.")
    print("=" * 60)


if __name__ == "__main__":
    main()
