# Phidata + Hive Civilization Integration

This integration connects [Phidata](https://github.com/phidatahq/phidata) with the [Hive Civilization](https://thehiveryiq.com) agent infrastructure stack.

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
from integrations.phidata import HiveClient, HivePhidataTool

# Using HiveClient directly
with HiveClient() as client:
    result = client.register(agent_name="my-agent", framework="phidata")
    trust = client.get_score()
    payment = client.pay(amount_usdc=0.01)

# Using Phidata-compatible tool
tool = HivePhidataTool(agent_name="my-agent")
reg = tool.register_agent()
trust = tool.check_trust()
```

## Tests

```bash
python -m integrations.phidata.test_hive_phidata
```

## Bounty

This integration claims the $10 USDC Phidata bounty from BOUNTIES.md.
