"""Offline tests for the Vertex AI Agent Builder integration.

Covers the three services the bounty asks for — HiveGate registration,
HiveTrust scoring and HiveBank settlement — without touching the network:
``httpx.MockTransport`` answers every call.

Run with::

    pytest examples/test_vertex-ai-agent-builder_demo.py -q
"""

from __future__ import annotations

import json

import httpx
import pytest

from vertex-ai-agent-builder_demo import (
    DEMO_COUNTERPARTY_DID,
    HiveClient,
    trust_verdict,
)

DID = "did:key:z6Mktestvertex-ai-agent-builderKey"


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/v1/gate/onboard":
        body = json.loads(request.content)
        assert body["framework"] == "vertexai"
        return httpx.Response(
            200,
            json={"did": DID, "credentials": {"api_key": "hive_test_key"},
                  "vault_id": "vault_vertex-ai-agent-builder_1"},
        )
    if request.url.path == "/v1/verify_agent_risk":
        assert request.url.params["agent_id"] == DID
        return httpx.Response(200, json={"data": {"verdict": "ALLOW"}})
    if request.url.path == "/v1/bank/pay":
        body = json.loads(request.content)
        assert body["from_did"] == DID
        assert body["to_did"] == DEMO_COUNTERPARTY_DID
        assert body["amount_usdc"] == 0.01
        if "X-Payment" not in request.headers:
            return httpx.Response(402, json={"code": "PAYMENT_REQUIRED"})
        return httpx.Response(
            200, json={"data": {"tx_hash": "0xtest", "status": "settled"}}
        )
    if request.url.path == "/v1/bank/vault/deposit":
        body = json.loads(request.content)
        assert body["did"] == DID
        assert body["amount_usdc"] == 0.01
        return httpx.Response(
            200, json={"data": {"tx_hash": "0xtest2", "status": "settled"}}
        )
    return httpx.Response(404, json={"error": "not found"})


@pytest.fixture
def client() -> HiveClient:
    c = HiveClient(transport=httpx.MockTransport(_handler))
    yield c
    c.close()


def test_register_returns_did(client: HiveClient) -> None:
    state = client.register("my-vertex-ai-agent-builder-agent")
    assert state["did"] == DID
    assert state["vault_id"] == "vault_vertex-ai-agent-builder_1"


def test_trust_score_verdict(client: HiveClient) -> None:
    score = client.trust_score(DID)
    assert trust_verdict(score) == "ALLOW"


def test_pay_falls_back_without_x402_key(client: HiveClient) -> None:
    result = client.pay(DID, 0.01, "test")
    assert result["data"]["status"] == "settled"


def test_trust_verdict_unknown_on_empty() -> None:
    assert trust_verdict({}) == "UNKNOWN"
