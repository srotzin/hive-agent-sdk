# Hive AutoGPT Integration

Integration of [Hive Civilization SDK](https://github.com/srotzin/hive-agent-sdk) with [AutoGPT](https://github.com/Significant-Gravitas/AutoGPT).

## Features

- **HiveClient**: Wraps HiveGate (onboard), HiveTrust (risk verify), and HiveBank (payment graph) APIs
- **HiveAutoGPTPlugin**: AutoGPT-compatible plugin exposing three commands:
  - `hive_register` — Register on HiveGate and get a DID
  - `hive_trust_check` — Verify agent trust/risk level
  - `hive_pay` — Record a payment to another agent

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```python
from integrations.autogpt.hive_tools import HiveAutoGPTPlugin

plugin = HiveAutoGPTPlugin(agent_name="my-autogpt-agent")

# Register
result = plugin._cmd_register()
print(result["did"])

# Check trust
trust = plugin._cmd_trust("did:hive:some-agent")
print(trust["status"])

# Pay
payment = plugin._cmd_pay({"to_did": "did:hive:receiver", "amount": 10})
print(payment["status"])
```

## Tests

```bash
python -m pytest integrations/autogpt/test_hive_autogpt.py -v
```

## License

MIT
