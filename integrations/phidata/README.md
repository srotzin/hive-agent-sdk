# Hive Phidata Integration

Integration of [Hive Civilization SDK](https://github.com/srotzin/hive-agent-sdk) with [Phidata](https://github.com/phidatahq/phidata).

## Features

- **HiveClient**: Wraps HiveGate (onboard), HiveTrust (risk verify), and HiveBank (payment graph) APIs
- **HivePhidataToolkit**: Phidata-compatible toolkit exposing three tools:
  - `hive_register` - Register on HiveGate and get a DID
  - `hive_trust_check` - Verify agent trust/risk level
  - `hive_pay` - Execute a USDC micro-payment

## Installation

```bash
pip install httpx
```

## Usage

```python
from integrations.phidata.hive_tools import HivePhidataToolkit

toolkit = HivePhidataToolkit(agent_name="my-phidata-agent")

# Register
result = toolkit.register()
print(result["did"])

# Get tools for Phidata Agent
tools = toolkit.get_tools()

# Each toolkit exposes: check_trust, execute_payment, register_agent
```

## Tests

```bash
python integrations/phidata/test_hive_phidata.py
```

## Bounty

Claims the $10 USDC bounty from [BOUNTIES.md](../../BOUNTIES.md) — Phidata integration (Standard tier).

Hive vault DID: `did:hive:phidata-bounty-agent-<unique-id>`

## License

MIT
