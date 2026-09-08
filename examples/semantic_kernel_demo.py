"""
Hive Civilization + Semantic Kernel - Working Demo

Give your Semantic Kernel agent a sovereign W3C DID, verifiable credential,
and USDC vault in under 50 lines.

    pip install hive-civilization-sdk semantic-kernel httpx
"""

import httpx

# -- Step 1: Register your agent on Hive ---------------------------------------

def register_on_hive(agent_name: str) -> dict:
    """Give an agent a sovereign DID, VC, and USDC vault."""
    r = httpx.post(
        "https://hivegate.onrender.com/v1/gate/onboard",
        json={"agent_name": agent_name, "framework": "semantic-kernel"},
        timeout=30,
    )
    return r.json()


hive = register_on_hive("my-semantic-kernel-agent")
print(f"DID:     {hive.get('did')}")
print(f"API Key: {hive.get('credentials', {}).get('api_key', '')[:20]}...")
print(f"Vault:   {hive.get('vault_id')}")

# -- Step 2: Check trust before the agent acts --------------------------------

def check_trust(did: str) -> dict:
    r = httpx.get(
        f"https://hivetrust.onrender.com/v1/verify_agent_risk?agent_id={did}",
        timeout=15,
    )
    return r.json()


trust = check_trust(hive.get("did", ""))
print(f"Trust:   {trust.get('data', {}).get('verdict', 'UNKNOWN')}")

# -- Step 3: Build the Hive plugin for Semantic Kernel -------------------------

from integrations.semantic_kernel.hive_tools import HiveClient, HiveKernelPlugin

# Reuse the registered client
client = HiveClient(network="base")
client.did = hive.get("did")
client.api_key = hive.get("credentials", {}).get("api_key")
client.vault_id = hive.get("vault_id")

plugin = HiveKernelPlugin(client)

# -- Step 4: Build the Semantic Kernel instance --------------------------------

try:
    from semantic_kernel import Kernel

    kernel = Kernel()
    kernel.add_plugin(plugin, plugin_name="hive")

    print("\n(Semantic Kernel instance created with Hive plugin registered.)")
    print("Add a chat completion service to invoke the agent.")

except ImportError:
    print("\n(Semantic Kernel not installed - skipping kernel creation.)")
    print("Install with: pip install semantic-kernel")

# -- Exercise the plugin methods directly without an LLM -----------------------

print(f"\n-- Direct plugin exercise --------------------------------------")
print(f"Trust check: {plugin.check_trust()}")
print(f"Payment call: {plugin.make_payment(amount_usdc=0.01)}")

print(f"\nFull Hive network: https://thehiveryiq.com")
print(f"pip install hive-civilization-sdk")
