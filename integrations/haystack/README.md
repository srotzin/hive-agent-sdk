# Hive Civilization x Haystack

Connect [Haystack](https://github.com/deepset-ai/haystack) (by deepset) to the Hive Civilization SDK for sovereign agent identity, trust scoring, and USDC micropayments.

## Quick Start

```bash
pip install haystack-ai httpx
```

```python
from integrations.haystack import HiveHaystackPipeline

# Run the full pipeline: register -> trust -> pay
pipeline = HiveHaystackPipeline(agent_name="my-haystack-agent")
pipeline.register()
result = pipeline.run()

print(f"DID:       {result['did']}")
print(f"Vault:     {result['vault_id']}")
print(f"Verdict:   {result['trust_verdict']}")
print(f"Payment:   {result['payment_status']}")
```

## Components

| Component | Hive Service | Description |
|-----------|-------------|-------------|
| `HiveRegisterComponent` | HiveGate | Register agent, receive W3C DID |
| `HiveTrustComponent` | HiveTrust | Check KYA trust verdict (ALLOW/REVIEW/BLOCK) |
| `HivePayComponent` | HiveBank | Execute USDC micro-payment on Base L2 |
| `HiveHaystackPipeline` | All | Convenience wrapper chaining all three |

## Usage as Haystack Pipeline Steps

```python
from integrations.haystack import (
    HiveRegisterComponent,
    HiveTrustComponent,
    HivePayComponent,
)

# Register
reg = HiveRegisterComponent(agent_name="my-agent")
reg_result = reg.run()
print(f"Registered: {reg_result['did']}")

# Check trust
trust = HiveTrustComponent(hive=reg.hive)
trust_result = trust.run()
print(f"Verdict: {trust_result['verdict']}")

# Pay
pay = HivePayComponent(hive=reg.hive)
pay_result = pay.run(amount_usdc=0.01)
print(f"Payment: {pay_result['status']}")
```

## Integration Pattern

The integration follows the standard Hive three-step pattern:

1. **Identity** — `HiveRegisterComponent.run()` calls `HiveGate /v1/gate/onboard` to register the agent and receive a sovereign W3C DID (`did:hive:...`) plus API credentials and a vault ID.

2. **Trust** — `HiveTrustComponent.run()` calls `HiveTrust /v1/verify_agent_risk` to fetch the agent's KYA (Know Your Agent) trust verdict. Returns `ALLOW`, `REVIEW`, or `BLOCK`.

3. **Payment** — `HivePayComponent.run()` calls `HiveBank /v1/bank/graph/record` to execute a USDC micro-payment on the Agent Transaction Graph. If the x402 payment layer is active, the response contains payment instructions for on-chain settlement on Base L2.

## Testing

```bash
# Standalone (no pytest needed)
python -m integrations.haystack.test_hive_haystack

# With pytest
pip install pytest
pytest integrations/haystack/test_hive_haystack.py -v
```

## Files

| File | Description |
|------|-------------|
| `hive_components.py` | HiveClient + Haystack component wrappers |
| `test_hive_haystack.py` | Integration tests (standalone + pytest) |
| `__init__.py` | Package exports |
| `requirements.txt` | Python dependencies |
