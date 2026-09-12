# MetaGPT + Hive Civilization Integration

This integration connects [MetaGPT](https://github.com/geekan/MetaGPT) with the [Hive Civilization](https://thehiveryiq.com) agent infrastructure stack.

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
from integrations.metagpt import HiveClient, HiveMetaGPTAction

# Using HiveClient directly
with HiveClient() as client:
    result = client.register(agent_name="my-agent", framework="metagpt")
    print(f"DID: {result['did']}")
    
    trust = client.get_score()
    print(f"Trust: {trust['verdict']}")

# Using MetaGPT-compatible action
action = HiveMetaGPTAction(agent_name="my-agent")
reg = action.register_agent()
trust = action.check_trust()
```

## Tests

```bash
python -m integrations.metagpt.test_hive_metagpt
```

## Bounty

This integration claims the $10 USDC MetaGPT bounty from [BOUNTIES.md](../../BOUNTIES.md).
