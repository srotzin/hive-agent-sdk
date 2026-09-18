# MetaGPT + Hive Civilization Integration

Integration of [Hive Civilization SDK](https://github.com/srotzin/hive-agent-sdk) with [MetaGPT](https://github.com/geekan/MetaGPT).

## Features

- **HiveClient**: Wraps HiveGate (onboard), HiveTrust (risk verify), and HiveBank (payment graph) APIs
- **HiveMetaGPTToolkit**: MetaGPT-compatible toolkit exposing three actions:
  - `HiveRegisterAction` - Register on HiveGate and get a DID
  - `HiveTrustAction` - Verify agent trust/risk level
  - `HivePayAction` - Execute a USDC micro-payment

## Installation

```bash
pip install httpx
```

## Usage

```python
from integrations.metagpt.hive_components import HiveMetaGPTToolkit

toolkit = HiveMetaGPTToolkit(agent_name="my-metagpt-agent")

# Register
result = toolkit.register()
print(result["did"])

# Get actions for MetaGPT
actions = toolkit.get_actions()

# Each action has an async run() method
```

## Tests

```bash
python integrations/metagpt/test_hive_metagpt.py
```

## Bounty

Claims the $10 USDC bounty from [BOUNTIES.md](../../BOUNTIES.md) — MetaGPT integration (Standard tier).

Hive vault DID: `did:hive:metagpt-bounty-agent-<unique-id>`

## License

MIT
