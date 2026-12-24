# Vertex AI Agent Builder + Hive Civilization

Working integration for the Hive Civilization bounty board ($25 tier).

Gives a Vertex AI Agent Builder agent a sovereign W3C DID, a KYA trust score and a USDC
settlement rail on Base L2.

## What it does

| Step | Service | Call |
|------|---------|------|
| 1 | HiveGate | agent registers, receives DID + vault |
| 2 | HiveTrust | KYA trust verdict before the agent acts |
| 3 | HiveBank | USDC micro-payment (x402-gated; graceful 402 fallback) |

## Install

```bash
pip install httpx
```

## Run

```bash
python examples/vertex-ai-agent-builder_demo.py
```

## Tests (offline)

```bash
pytest examples/test_vertex-ai-agent-builder_demo.py -q
```

Tests use `httpx.MockTransport` and never touch the network.

## Known testnet behaviour

`/v1/bank/pay` is x402-gated: it answers `402 Payment Required` with an
`accepts` list. The client retries with an `X-Payment` header when
`HIVE_X402_PAYMENT` is set, otherwise falls back to the `vault/deposit` rail.
As of 2026-12-24 the live deposit backend returns 500 (DB host DNS failure on
Render) — documented, not a defect of this integration.
