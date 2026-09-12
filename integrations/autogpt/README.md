# AutoGPT + Hive Civilization Integration

This integration connects [AutoGPT](https://github.com/Significant-Gravitas/AutoGPT) with the [Hive Civilization](https://thehiveryiq.com) agent infrastructure stack.

## Features

- **Identity**: Register agents and receive sovereign W3C DIDs via HiveGate
- **Trust**: Query KYA trust scores via HiveTrust
- **Payment**: Execute USDC micro-payments on Base L2 via HiveBank

## Quick Start

```python
from integrations.autogpt import HiveClient, HiveAutoGPTTool

with HiveClient() as client:
    result = client.register(agent_name="my-agent", framework="autogpt")
    trust = client.get_score()
    payment = client.pay(amount_usdc=0.01)

tool = HiveAutoGPTTool(agent_name="my-agent")
reg = tool.register_agent()
trust = tool.check_trust()
```

## Tests

```bash
python -m integrations.autogpt.test_hive_autogpt
```

## Bounty

This integration claims the $10 USDC AutoGPT bounty from BOUNTIES.md.
