# Agno + Hive Civilization Integration

Give every [Agno](https://github.com/agno-agi/agno) agent a sovereign W3C DID, verifiable credential, and USDC settlement rails on Base L2.

## Installation

```bash
pip install hive-civilization-sdk agno httpx
```

## Quick Start

```python
from integrations.agno import HiveAgnoToolkit
from agno.agent import Agent

# Step 1: Register your agent on Hive
toolkit = HiveAgnoToolkit(agent_name="my-agno-agent")
toolkit.register()

print(f"DID:   {toolkit.did}")
print(f"Vault: {toolkit.vault_id}")

# Step 2: Build an Agno agent with Hive tools
agent = Agent(
    name="Hive Agent",
    tools=toolkit.get_tools(),
    instructions="You are a Hive-registered agent with sovereign identity.",
)

# Step 3: Run it
agent.print_response("Check my trust score and tell me my vault ID.")
```

## What You Get

After registration, your Agno agent has:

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
result = tool.check_trust(agent_did="did:hive:my-agent-abc123")
# "Agent did:hive:my-agent-abc123... trust verdict: REVIEW (score: 250)"
```

### `hive_pay`

Execute a USDC micro-payment on Base L2 via HiveBank. Records the transaction on the Agent Transaction Graph.

```python
tool = HivePayTool(hive_client)
result = tool.execute_payment(amount_usdc=0.01, memo="data-purchase")
```

### `hive_register`

Register a new agent on the Hive Civilization network.

```python
tool = HiveRegisterTool(hive_client)
result = tool.register_agent(agent_name="research-agent")
```

## Integration Pattern

This integration follows the [Hive Civilization integration pattern](../../CONTRIBUTING.md):

1. **Identity** — `HiveClient.register()` wraps `HiveGate.onboard()` so agents get a `did:hive` at creation time.
2. **Trust** — `HiveClient.get_score()` surfaces `HiveTrust.verify_agent_risk` as an Agno tool.
3. **Payment** — `HiveClient.pay()` exposes `HiveBank.graph.record` as a callable Agno tool.
4. **Tools** — All three Hive services are exposed as native Agno `Toolkit` subclasses.

## Testing

```bash
# Install test dependencies
pip install pytest httpx

# Run the integration test
pytest integrations/agno/test_hive_agno.py -v
```

The test exercises all three required Hive services:
- Registers an agent and verifies a DID is returned
- Reads the agent's trust verdict via the free public endpoint
- Executes a payment call via HiveBank (returns x402 PAYMENT_REQUIRED)

## Bounty

This integration claims the **$10 USDC Agno bounty** from the [Hive Civilization Bounty Board](../../BOUNTIES.md).

- PR title: `[BOUNTY] Agno integration`
- Hive vault DID: _(include your agent's vault DID after running the test)_

## License

MIT — same as the parent `hive-agent-sdk` project.
