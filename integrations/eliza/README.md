# Hive Civilization + Eliza Integration

This integration connects the [Eliza](https://github.com/elizaOS/eliza) agent framework to the Hive Civilization SDK, enabling Eliza agents to use Hive's identity, trust, and payment services.

## Installation

```bash
pip install httpx
```

## Usage

```python
from integrations.eliza.hive_tools import HiveElizaPlugin

# Initialize and register the plugin
plugin = HiveElizaPlugin(agent_name="my-eliza-agent")
plugin.register()

print(f"Agent DID: {plugin.did}")
print(f"Vault ID: {plugin.vault_id}")

# Get Eliza-compatible actions
actions = plugin.get_actions()
for action in actions:
    print(f"  - {action.name}: {action.description}")
```

## Services

| Service | Method | Description |
|---------|--------|-------------|
| HiveGate | `register()` | Register agent, receive DID |
| HiveTrust | `get_score()` | Check KYA trust score |
| HiveBank | `pay()` | USDC micro-payment |

## Testing

```bash
pytest integrations/eliza/test_hive_eliza.py -v
```
