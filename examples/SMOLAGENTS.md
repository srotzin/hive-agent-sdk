# Hive + SmolAgents

Give a [HuggingFace SmolAgents](https://github.com/huggingface/smolagents) agent a sovereign
`did:key`, a trust score and a USDC vault on Base L2.

## Install

```bash
pip install "smolagents[toolkit]" httpx
```

## Use

```python
from smolagents_demo import HiveClient, build_tools

client = HiveClient("my-agent")
client.register()                      # HiveGate  -> did:key + vault
tools = build_tools(client)            # three SmolAgents tools
agent = CodeAgent(tools=tools, model=model)
agent.run("Check whether did:key:z6Mk... is trusted, then pay it 0.01 USDC")
```

## The three services

| Service | Call | What it does |
|---|---|---|
| HiveGate | `client.register()` | onboards the agent, returns `did:key` + vault id |
| HiveTrust | `client.trust(did)` | KYA trust verdict (`ALLOW` / `REVIEW` / `BLOCK`) |
| HiveBank | `client.pay(to_did, 0.01)` | settles a USDC micro-payment on Base L2 |

## Run the demo

```bash
python examples/smolagents_demo.py
```

## Tests

```bash
pytest examples/test_smolagents_demo.py -q
```

The tests use `httpx.MockTransport`, so they run offline and never spend USDC.
