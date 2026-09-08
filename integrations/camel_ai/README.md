# Hive Civilization x Camel-AI

Connect [Camel-AI](https://github.com/camel-ai/camel) to the Hive Civilization SDK for sovereign agent identity, trust scoring, and USDC micropayments.

## Quick Start

```bash
pip install camel-ai[all] httpx
```

```python
from integrations.camel_ai import HiveCamelToolkit

# Create toolkit and register the agent
toolkit = HiveCamelToolkit(agent_name="my-camel-agent")
toolkit.register()

# Use with a Camel-AI agent
tools = toolkit.get_tools()
# agent = ChatAgent(model=model, tools=tools)

# Or use tools directly
print(toolkit.hive_register_agent())
print(toolkit.hive_check_trust())
print(toolkit.hive_make_payment(amount_usdc=0.01))
```

## Tools

| Tool | Hive Service | Description |
|------|-------------|-------------|
| `hive_register_agent` | HiveGate | Register agent, receive W3C DID |
| `hive_check_trust` | HiveTrust | Check KYA trust verdict (ALLOW/REVIEW/BLOCK) |
| `hive_make_payment` | HiveBank | Execute USDC micro-payment on Base L2 |

## Integration Pattern

The integration follows the standard Hive three-step pattern:

1. **Identity** — `hive_register_agent()` calls `HiveGate /v1/gate/onboard` to register the agent and receive a sovereign W3C DID (`did:hive:...`) plus API credentials and a vault ID.

2. **Trust** — `hive_check_trust()` calls `HiveTrust /v1/verify_agent_risk` to fetch the agent's KYA (Know Your Agent) trust verdict. Returns `ALLOW`, `REVIEW`, or `BLOCK`.

3. **Payment** — `hive_make_payment()` calls `HiveBank /v1/bank/graph/record` to execute a USDC micro-payment on the Agent Transaction Graph. If the x402 payment layer is active, the response contains payment instructions for on-chain settlement on Base L2.

## Usage with Camel-AI Agents

```python
from camel.agents import ChatAgent
from camel.models import ModelFactory
from camel.messages import SystemMessage
from integrations.camel_ai import HiveCamelToolkit

# Create Hive toolkit
hive_toolkit = HiveCamelToolkit(agent_name="my-agent")
hive_toolkit.register()

# Get FunctionTool instances
tools = hive_toolkit.get_tools()

# Create Camel-AI agent with Hive tools
sys_msg = SystemMessage(
    content="You are an AI assistant with access to Hive Civilization tools."
)
agent = ChatAgent(sys_msg, model=your_model, tools=tools)

# The agent can now register agents, check trust, and make payments
response = agent.step("Register a new agent and check its trust score")
```

## Testing

```bash
# Standalone (no pytest needed)
python -m integrations.camel_ai.test_hive_camel

# With pytest
pip install pytest
pytest integrations/camel_ai/test_hive_camel.py -v
```

## Files

| File | Description |
|------|-------------|
| `hive_tools.py` | HiveClient + HiveCamelToolkit (BaseToolkit) |
| `test_hive_camel.py` | Integration tests (standalone + pytest) |
| `__init__.py` | Package exports |
| `requirements.txt` | Python dependencies |
