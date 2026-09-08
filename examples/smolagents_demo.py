"""
Hive Civilization + SmolAgents - Working Demo

Give your SmolAgents agent a sovereign W3C DID, verifiable credential,
and USDC vault in under 50 lines.

    pip install hive-civilization-sdk smolagents httpx
"""

import httpx

# -- Step 1: Register your agent on Hive ---------------------------------------

def register_on_hive(agent_name: str) -> dict:
    """Give an agent a sovereign DID, VC, and USDC vault."""
    r = httpx.post(
        "https://hivegate.onrender.com/v1/gate/onboard",
        json={"agent_name": agent_name, "framework": "smolagents"},
        timeout=30,
    )
    return r.json()


hive = register_on_hive("my-smolagent")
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

# -- Step 3: Define Hive-aware tools for SmolAgents ---------------------------

from integrations.smolagents.hive_tools import HiveClient, HiveTrustTool, HivePayTool

# Reuse the registered client
client = HiveClient(network="base")
client.did = hive.get("did")
client.api_key = hive.get("credentials", {}).get("api_key")
client.vault_id = hive.get("vault_id")

tools = [
    HiveTrustTool(client),
    HivePayTool(client),
]

# -- Step 4: Build the SmolAgents agent ---------------------------------------

try:
    from smolagents import ToolCallingAgent, HfApiModel

    agent = ToolCallingAgent(
        tools=tools,
        model=HfApiModel(),
    )

    # -- Step 5: Run it --------------------------------------------------------
    result = agent.run(
        "Check the trust score of my agent, then record a $0.01 USDC payment "
        "for data access."
    )
    print(f"\n-- Result -------------------------------------------------------")
    print(result)

except ImportError:
    print("\n(SmolAgents not installed - skipping agent execution.)")
    print("Install with: pip install smolagents")

# -- Exercise the tools directly without an LLM -------------------------------

print(f"\n-- Direct tool exercise -----------------------------------------")
trust_tool = HiveTrustTool(client)
print(f"Trust check: {trust_tool.forward()}")

pay_tool = HivePayTool(client)
print(f"Payment call: {pay_tool.forward(amount_usdc=0.01)}")

print(f"\nFull Hive network: https://thehiveryiq.com")
print(f"pip install hive-civilization-sdk")
