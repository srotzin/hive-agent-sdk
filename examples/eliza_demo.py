"""
Demo: Hive Civilization + Eliza integration.

Run:
    python -m examples.eliza_demo
"""

from __future__ import annotations

import json

from integrations.eliza.hive_tools import HiveElizaPlugin


def main() -> None:
    print("=== Hive + Eliza Demo ===\n")

    plugin = HiveElizaPlugin(agent_name="eliza-demo-agent")
    print("Registering agent...")
    result = plugin.register()
    print(f"  DID:   {plugin.did}")
    print(f"  Vault: {plugin.vault_id}")

    print("\nGetting actions...")
    actions = plugin.get_actions()
    for action in actions:
        print(f"  - {action.name}: {action.description}")

    print("\nExecuting trust check...")
    trust_action = next(a for a in actions if a.name == "hive_trust_check")
    output = trust_action.execute()
    print(f"  Result: {output}")

    print("\nExecuting payment...")
    pay_action = next(a for a in actions if a.name == "hive_pay")
    output = pay_action.execute(amount_usdc=0.01)
    print(f"  Result: {output}")

    print("\n=== Demo complete ===")


if __name__ == "__main__":
    main()
