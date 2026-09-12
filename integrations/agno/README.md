# Agno + Hive Civilization Integration

This integration connects [Agno](https://github.com/agno-agi/agno) with the [Hive Civilization](https://thehiveryiq.com) agent infrastructure stack.

## Features

- **Identity**: Register agents and receive sovereign W3C DIDs via HiveGate
- **Trust**: Query KYA trust scores via HiveTrust
- **Payment**: Execute USDC micro-payments on Base L2 via HiveBank

## Installation

```bash
pip install httpx
```

## Quick Start

```python
from integrations.agno import HiveClient, HiveAgnoTool

# Using HiveClient directly
with HiveClient() as client:
    result = client.register(agent_name="my-agent", framework="agno")
    trust = client.get_score()
    payment = client.pay(amount_usdc=0.01)

# Using Agno-compatible tool
tool = HiveAgnoTool(agent_name="my-agent")
reg = tool.register_agent()
trust = tool.check_trust()
```

## Tests

```bash
python -m integrations.agno.test_hive_agno
```

## Bounty

This integration claims the $10 USDC Agno bounty from BOUNTIES.md.
