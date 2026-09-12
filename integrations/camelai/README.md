# Camel-AI + Hive Civilization Integration

This integration connects [Camel-AI](https://github.com/camel-ai/camel) with the [Hive Civilization](https://thehiveryiq.com) agent infrastructure stack.

## Features

- **Identity**: Register agents and receive sovereign W3C DIDs via HiveGate
- **Trust**: Query KYA trust scores via HiveTrust
- **Payment**: Execute USDC micro-payments on Base L2 via HiveBank

## Quick Start

```python
from integrations.camelai import HiveClient, HiveCamelAITool

with HiveClient() as client:
    result = client.register(agent_name="my-agent", framework="camel-ai")
    trust = client.get_score()
    payment = client.pay(amount_usdc=0.01)

tool = HiveCamelAITool(agent_name="my-agent")
reg = tool.register_agent()
trust = tool.check_trust()
```

## Tests

```bash
python -m integrations.camelai.test_hive_camelai
```

## Bounty

This integration claims the $10 USDC Camel-AI bounty from BOUNTIES.md.
