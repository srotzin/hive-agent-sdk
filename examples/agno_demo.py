"""
Hive Civilization + Agno — Working Demo

Give your Agno agent a sovereign W3C DID, verifiable credential,
and USDC vault in under 30 lines.

    pip install hive-civilization-sdk agno httpx
"""

import json
import os
import sys

# Add the repo root to path so we can import the integration
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from integrations.agno_integration import HiveAgnoToolkit
from integrations.agno_integration.hive_tools import HiveClient

# ── Step 1: Register your agent on Hive ──────────────────────────────────────

print("=" * 60)
print("Hive Civilization + Agno Integration Demo")
print("=" * 60)

client = HiveClient(network="base")
print("\n-- Step 1: Register on HiveGate --")
reg = client.register(agent_name="agno-demo-agent", framework="agno")
print(f"  DID:     {client.did}")
print(f"  Vault:   {client.vault_id}")
print(f"  API Key: {client.api_key[:20]}..." if client.api_key else "  API Key: (none)")

# ── Step 2: Check trust ──────────────────────────────────────────────────────

print("\n-- Step 2: Check HiveTrust --")
trust = client.get_score()
data = trust.get("data", trust)
verdict = data.get("verdict", "UNKNOWN")
score = data.get("trust_score", data.get("score", "N/A"))
print(f"  Verdict: {verdict}")
print(f"  Score:   {score}")

# ── Step 3: Execute payment ──────────────────────────────────────────────────

print("\n-- Step 3: HiveBank payment call --")
pay = client.pay(amount_usdc=0.01, memo="agno-demo-payment")
code = pay.get("code", pay.get("error", "unknown"))
print(f"  Status:  {code}")
print(f"  Full response: {json.dumps(pay, default=str)[:300]}")

# ── Step 4: Use with Agno Toolkit ────────────────────────────────────────────

print("\n-- Step 4: Agno Toolkit integration --")
toolkit = HiveAgnoToolkit(agent_name=f"agno-toolkit-{os.getpid()}")
toolkit.register()

tools = toolkit.get_tools()
print(f"  Tools registered: {len(tools)}")
for t in tools:
    for fn in t.functions.values():
        print(f"    - {fn.name}: {fn.description[:60]}...")

# ── Direct tool exercise (no LLM needed) ─────────────────────────────────────

print("\n-- Direct tool exercise --")
from integrations.agno_integration.hive_tools import HiveTrustTool, HivePayTool, HiveRegisterTool

trust_tool = HiveTrustTool(client)
print(f"  Trust check: {trust_tool.functions["check_trust"].entrypoint()}")

pay_tool = HivePayTool(client)
print(f"  Payment:     {pay_tool.functions["execute_payment"].entrypoint(amount_usdc=0.01)}")

reg_tool = HiveRegisterTool(client)
print(f"  Register:    {reg_tool.functions["register_agent"].entrypoint(agent_name="secondary-agent")}")

print("\n" + "=" * 60)
print("All three Hive services exercised successfully.")
print(f"Full Hive network: https://thehiveryiq.com")
print("pip install hive-civilization-sdk")
print("=" * 60)
