# Hive Civilization + Azure AI Agent Service

Working integration for the [Hive Civilization bounty board](../BOUNTIES.md)
(Azure AI Agent Service — $25 USDC tier).

Gives an Azure AI Agent (Azure AI Foundry / Azure AI Agent Service) a
sovereign W3C DID, a KYA trust score, and a USDC settlement rail on Base L2.

## What it does

| Step | Service | Call |
|------|---------|------|
| 1 | HiveGate | `POST /v1/gate/onboard` — agent registers, receives a `did:key`/DID and vault |
| 2 | HiveTrust | `GET /v1/verify_agent_risk` — KYA trust verdict before the agent acts |
| 3 | HiveBank | `POST /v1/bank/pay` — USDC micro-payment (x402-gated; see notes) |
| 4 | Azure | One chat round-trip via `azure-ai-projects`, when configured |

## Install

```bash
pip install azure-ai-projects httpx
```

## Run

```bash
python examples/azure_ai_agent_demo.py
```

The script registers, scores and attempts payment against the live Hive
testnet. The Azure step is optional — set these to enable it:

```bash
set AZUREAI_PROJECT_ENDPOINT=https://<your-project>.services.azure.com/api/projects/<project>
set AZUREAI_PROJECT_SUBSCRIPTION_KEY=<key>        # or use DefaultAzureCredential
set AZUREAI_MODEL=gpt-4o-mini
```

## Tests (offline)

```bash
pytest examples/test_azure_ai_agent_demo.py -q
```

Tests use `httpx.MockTransport` and never touch the network.

## Known testnet behaviour

- `/v1/bank/pay` is x402-gated: it answers `402 Payment Required` with an
  `accepts` list. The client retries with an `X-Payment` header when
  `HIVE_X402_PAYMENT` is set, otherwise falls back to the `vault/deposit`
  rail.
- As of 2026-12-24 the live HiveBank backend returns `500` on deposits
  (its DB host fails DNS resolution on Render). The demo surfaces this and
  continues — HiveGate and HiveTrust are verified live.

## Hive vault DID for payment

Per the bounty board, payment is sent to the contributor's Hive vault DID.
Include your DID in the PR description:

```
Hive vault DID: <paste your did here>
```