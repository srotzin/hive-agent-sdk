#!/usr/bin/env python3
"""
Phidata + Hive Civilization demo.
Run: python examples/phidata_demo.py
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from integrations.phidata import HiveClient, HivePhidataTool

def main():
    print("=" * 60)
    print("Hive Civilization x Phidata Demo")
    print("=" * 60)

    with HiveClient() as client:
        print("\n[1] Registering agent via HiveGate...")
        reg = client.register(agent_name="phidata-demo-agent", framework="phidata")
        print(f"    DID:     {reg['did']}")
        print(f"    Vault:   {reg.get('vault_id', 'N/A')}")

        print("\n[2] Checking trust via HiveTrust...")
        trust = client.get_score()
        print(f"    Verdict: {trust['verdict']}")

        print("\n[3] Executing payment via HiveBank...")
        pay = client.pay(amount_usdc=0.01, memo="phidata-demo")
        print(f"    Status:  {pay.get('status', 'N/A')}")

    print("\n--- Phidata Tool Wrapper ---")
    tool = HivePhidataTool(agent_name="phidata-tool-demo")
    reg = tool.register_agent()
    print(f"    Tool DID: {reg['did']}")
    trust = tool.check_trust()
    print(f"    Tool Verdict: {trust['verdict']}")

    print("\n" + "=" * 60)
    print("Demo complete!")

if __name__ == "__main__":
    main()
