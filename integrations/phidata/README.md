# Hive Phidata Integration

Integration of [Hive Civilization SDK](https://github.com/srotzin/hive-agent-sdk) with [Phidata](https://github.com/phidatahq/phidata).

## Features

- **HiveClient**: Wraps HiveGate (onboard), HiveTrust (risk verify), and HiveBank (payment graph) APIs
- **HivePhidataToolkit**: Phidata-compatible toolkit exposing three tools:
  - `hive_register` - Register on HiveGate and get a DID
  - `hive_trust_check` - Verify agent trust/risk level
  - `hive_pay` - Record a payment to another agent

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```python
from integrations.phidata.hive_tools import HivePhidataToolkit

toolkit = HivePhidataToolkit(agent_name="my-phidata-agent")

# Register
result = toolkit._cmd_register()
print(result["did"])

# Check trust
trust = toolkit._cmd_trust("did:hive:some-agent")
print(trust["status"])

# Pay
payment = toolkit._cmd_pay({"to_did": "did:hive:receiver", "amount": 10})
print(payment["status"])
```

## Tests

```bash
python -m pytest integrations/phidata/test_hive_phidata.py -v
```

## License

MIT
