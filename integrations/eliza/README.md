# Eliza + Hive Civilization Integration

This integration connects [Eliza](https://github.com/elizaOS/eliza) with the [Hive Civilization](https://thehiveryiq.com) agent infrastructure stack.

## Features

- **Identity**: Register agents and receive sovereign W3C DIDs via HiveGate
- **Trust**: Query KYA trust scores via HiveTrust
- **Payment**: Execute USDC micro-payments on Base L2 via HiveBank

## Quick Start

```python
from integrations.eliza import HiveClient, HiveElizaTool

with HiveClient() as client:
    result = client.register(agent_name="my-agent", framework="eliza")
    trust = client.get_score()
    payment = client.pay(amount_usdc=0.01)

tool = HiveElizaTool(agent_name="my-agent")
reg = tool.register_agent()
trust = tool.check_trust()
```

## Tests

```bash
python -m integrations.eliza.test_hive_eliza
```

## Bounty

This integration claims the $10 USDC Eliza bounty from BOUNTIES.md.
