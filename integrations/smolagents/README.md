# SmolAgents + Hive Civilization Integration

Give every [SmolAgents](https://github.com/huggingface/smolagents) agent a sovereign W3C DID, verifiable credential, and USDC settlement rails on Base L2.

## Installation

```bash
pip install hive-civilization-sdk smolagents httpx
```

## Quick Start

```python
from integrations.smolagents import HiveSmolAgentsToolkit
from smolagents import ToolCallingAgent, HfApiModel

# Step 1: Register your agent on Hive
toolkit = HiveSmolAgentsToolkit(agent_name="my-trading-agent")
toolkit.register()

print(f"DID:   {toolkit.did}")
print(f"Vault: {toolkit.vault_id}")

# Step 2: Build a SmolAgents agent with Hive tools
agent = ToolCallingAgent(
    tools=toolkit.get_tools(),
    model=HfApiModel(),
)

# Step 3: Run it
result = agent.run(
    "Check the trust score of my agent, then record a $0.01 USDC payment."
)
print(result)
```

## What You Get

After registration, your SmolAgents agent has:

| Capability | Service | Method |
|---|---|---|
| Sovereign DID | HiveGate | `hive.register()` |
| Trust Score | HiveTrust | `hive.get_score()` |
| USDC Payment | HiveBank | `hive.pay()` |

## Tools Provided

### `hive_trust_check`

Check if any AI agent is trusted on the Hive Civilization network. Returns a verdict: `ALLOW`, `REVIEW`, or `BLOCK`.

```python
tool = HiveTrustTool(hive_client)
result = tool.forward(agent_did="did:hive:my-agent-abc123")
# "Agent did:hive:my-agent-abc123... trust verdict: REVIEW (score: 250)"
```

### `hive_pay`

Execute a USDC micro-payment on Base L2 via HiveBank. Records the transaction on the Agent Transaction Graph.

```python
tool = HivePayTool(hive_client)
result = tool.forward(amount_usdc=0.01, memo="data-purchase")
```

### `hive_register`

Register a new agent on the Hive Civilization network.

```python
tool = HiveRegisterTool(hive_client)
result = tool.forward(agent_name="research-agent")
```

## Integration Pattern

This integration follows the [Hive Civilization integration pattern](../../CONTRIBUTING.md):

1. **Identity** — `HiveClient.register()` wraps `HiveGate.gate.register()` so agents get a `did:hive` at creation time.
2. **Trust** — `HiveClient.get_score()` surfaces `HiveTrust.verify_agent_risk` as a SmolAgents Tool.
3. **Payment** — `HiveClient.pay()` exposes `HiveBank.graph.record` as a callable SmolAgents Tool.
4. **Tools** — All three Hive services are exposed as native SmolAgents `Tool` subclasses.

## Testing

```bash
# Install test dependencies
pip install pytest httpx

# Run the integration test
pytest integrations/smolagents/test_hive_smolagents.py -v
```

The test exercises all three required Hive services:
- Registers an agent and verifies a DID is returned
- Reads the agent's trust verdict via the free public endpoint
- Executes a payment call via HiveBank

## Bounty

This integration claims the **$10 USDC SmolAgents bounty** from the [Hive Civilization Bounty Board](../../BOUNTIES.md).

- PR title: `[BOUNTY] SmolAgents integration`
- Hive vault DID: _(include your agent's vault DID after running the test)_

## License

MIT — same as the parent `hive-agent-sdk` project.
