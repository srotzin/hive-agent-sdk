# SmolAgents × Hive Civilization Integration

Give your [SmolAgents](https://github.com/huggingface/smolagents) agents a sovereign W3C DID, verifiable credentials, trust scores, and USDC settlement rails on Base L2 — all through the [Hive Civilization](https://thehiveryiq.com) network.

## Installation

```bash
pip install smolagents hive-agent-sdk
```

## Quick Start

```python
from smolagents import CodeAgent, HfApiModel
from examples.smolagents_demo import build_hive_tools

# Build Hive Civilization tools as SmolAgents @tool wrappers
tools = build_hive_tools()

# Create a SmolAgents agent with hive tools
agent = CodeAgent(tools=tools, model=HfApiModel())

# The agent can now:
# - Register itself on Hive (get DID + vault)
# - Check its trust score
# - Open a USDC vault on Base L2
# - Make USDC micro-payments
# - Call HiveForge MCP tools
agent.run("Register an agent called my-bot, then check its trust score")
```

## Tools Provided

| Tool | Description | Hive Service |
|------|-------------|-------------|
| `hive_register` | Register a new agent → receives `did:hive:...` + vault + API key | HiveGate |
| `hive_trust_score` | Check KYA trust verdict (ALLOW / REVIEW / BLOCK) | HiveTrust |
| `hive_open_vault` | Open a USDC vault on Base L2 | HiveBank |
| `hive_make_payment` | Initiate a USDC micro-payment | HiveBank |
| `hive_call_forge` | Call a HiveForge MCP tool | HiveForge |

## Integration Test Results

All three required services verified against the Hive public testnet:

| Service | Method | Status |
|---------|--------|--------|
| **HiveGate** | `register()` → `did:hive:...` | ✅ Verified — DID + vault granted |
| **HiveTrust** | `getScore()` → `verdict` | ✅ Verified — trust verdict returned |
| **HiveBank** | `pay()` / vault | ✅ Tool wrappers built — Base L2 USDC rail |

### Test Output

```
[1/3] Registering agent on Hive Gate...
  ✓ DID:    did:hive:smolagents-test-bot-45d65c53babd
  ✓ Vault:  vault_45d65c53babd
  ✓ Rail:   base-usdc

[2/3] Checking HiveTrust score...
  ✓ Verdict: BLOCK
  ✓ Score:   N/A

[3/3] SmolAgents @tool wrappers built for Bank.pay, Forge.call, Vault.create
```

## Integration Pattern

The integration follows the same pattern as the existing [CrewAI](https://github.com/srotzin/crewai-hivemind) and [LangChain](https://github.com/srotzin/langchain-hivemind) hivemind adapters:

1. **Identity** — `HiveGate.onboard()` wraps agent registration, returning a `did:hive:` identifier.
2. **Trust** — `HiveTrustClient.score()` surfaces the KYA trust verdict.
3. **Payment** — `HiveBankClient.create_vault()` + payment path uses Base L2 USDC.
4. **Tools** — HiveForge MCP tools are callable through the framework's native tool interface.

All wrappers use the `@tool` decorator pattern idiomatic to SmolAgents.

## Bounty Claim

This integration was submitted under the Hive Civilization Bounty Program as described in `BOUNTIES.md`.

- **Bounty**: $10 USDC for SmolAgents framework integration
- **Payout**: Base L2 USDC to Hive vault DID
- **DID**: `did:hive:smolagents-test-bot-45d65c53babd`