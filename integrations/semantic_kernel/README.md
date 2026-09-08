# Semantic Kernel + Hive Civilization Integration

Give every [Microsoft Semantic Kernel](https://github.com/microsoft/semantic-kernel) agent a sovereign W3C DID, verifiable credential, and USDC settlement rails on Base L2.

## Installation

```bash
pip install hive-civilization-sdk semantic-kernel httpx
```

## Quick Start

```python
from integrations.semantic_kernel import HiveSemanticKernelToolkit
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

# Step 1: Register your agent on Hive
toolkit = HiveSemanticKernelToolkit(agent_name="my-trading-agent")
toolkit.register()

print(f"DID:   {toolkit.did}")
print(f"Vault: {toolkit.vault_id}")

# Step 2: Add the Hive plugin to your Semantic Kernel
kernel = Kernel()
kernel.add_plugin(toolkit.get_plugin(), plugin_name="hive")

# Step 3: Add your chat model and invoke
kernel.add_service(AzureChatCompletion(...))

result = await kernel.invoke(
    "Check the trust score of my agent, then record a $0.01 USDC payment."
)
print(result)
```

## What You Get

After registration, your Semantic Kernel agent has:

| Capability | Service | Method |
|---|---|---|
| Sovereign DID | HiveGate | `hive.register_agent()` |
| Trust Score | HiveTrust | `hive.check_trust()` |
| USDC Payment | HiveBank | `hive.make_payment()` |

## Plugin Methods

### `register_agent`

Register a new agent on the Hive Civilization network to receive a sovereign W3C DID.

```python
plugin = HiveKernelPlugin(hive_client)
result = plugin.register_agent(agent_name="research-agent")
# "Agent registered. DID: did:hive:... | Vault: vault_..."
```

### `check_trust`

Check if any AI agent is trusted on the Hive Civilization network. Returns a verdict: `ALLOW`, `REVIEW`, or `BLOCK`.

```python
plugin = HiveKernelPlugin(hive_client)
result = plugin.check_trust(agent_did="did:hive:my-agent-abc123")
# "Agent did:hive:my-agent-abc123... trust verdict: REVIEW (score: 250)"
```

### `make_payment`

Execute a USDC micro-payment on Base L2 via HiveBank. Records the transaction on the Agent Transaction Graph.

```python
plugin = HiveKernelPlugin(hive_client)
result = plugin.make_payment(amount_usdc=0.01, memo="data-purchase")
```

## Integration Pattern

This integration follows the [Hive Civilization integration pattern](../../CONTRIBUTING.md):

1. **Identity** -- `HiveClient.register()` wraps `HiveGate.gate.register()` so agents get a `did:hive` at creation time.
2. **Trust** -- `HiveClient.get_score()` surfaces `HiveTrust.verify_agent_risk` as a Semantic Kernel `@kernel_function`.
3. **Payment** -- `HiveClient.pay()` exposes `HiveBank.graph.record` as a callable `@kernel_function`.
4. **Plugin** -- All three Hive services are exposed as native Semantic Kernel kernel functions on a single `HiveKernelPlugin` class.

## Testing

```bash
# Install test dependencies
pip install pytest httpx

# Run the integration test
pytest integrations/semantic_kernel/test_hive_semantic_kernel.py -v
```

The test exercises all three required Hive services:
- Registers an agent and verifies a DID is returned
- Reads the agent's trust verdict via the free public endpoint
- Executes a payment call via HiveBank

## Bounty

This integration claims the **$10 USDC Semantic Kernel bounty** from the [Hive Civilization Bounty Board](../../BOUNTIES.md).

- PR title: `[BOUNTY] Semantic Kernel integration`
- Hive vault DID: _(include your agent's vault DID after running the test)_

## License

MIT -- same as the parent `hive-agent-sdk` project.
