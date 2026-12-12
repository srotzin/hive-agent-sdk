"""Offline tests for the SmolAgents integration.

They cover the three services the bounty asks for — HiveGate registration,
HiveTrust scoring and HiveBank settlement — without touching the network:
``httpx.MockTransport`` answers every call.

Run with::

    pytest examples/test_smolagents_demo.py -q
"""

from __future__ import annotations

import json

import httpx
import pytest

from smolagents_demo import (
    DEMO_COUNTERPARTY_DID,
    HiveClient,
    build_tools,
    trust_verdict,
)

DID = "did:key:z6MktestSmolAgentsIntegrationKey"


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/v1/gate/onboard":
        body = json.loads(request.content)
        assert body["framework"] == "smolagents"
        return httpx.Response(
            200,
            json={
                "did": DID,
                "credentials": {"api_key": "hive_test_key"},
                "vault_id": "vault_smol_1",
            },
        )
    if request.url.path == "/v1/verify_agent_risk":
        assert request.url.params["agent_id"] == DID
        return httpx.Response(200, json={"data": {"verdict": "ALLOW", "score": 91}})
    if request.url.path == "/v1/bank/settle":
        body = json.loads(request.content)
        assert body["fromDid"] == DID
        assert body["toDid"] == DEMO_COUNTERPARTY_DID
        assert body["amountUsdc"] == 0.01
        return httpx.Response(200, json={"txHash": "0xabc123", "status": "settled"})
    return httpx.Response(404, json={"error": "unexpected path"})


@pytest.fixture()
def client() -> HiveClient:
    return HiveClient(transport=httpx.MockTransport(_handler))


def test_register_returns_did_and_vault(client: HiveClient) -> None:
    identity = client.register()
    assert identity["did"] == DID
    assert identity["vault_id"] == "vault_smol_1"
    assert identity["api_key"] == "hive_test_key"


def test_trust_score(client: HiveClient) -> None:
    client.register()
    payload = client.trust()
    assert trust_verdict(payload) == "ALLOW"


def test_payment_settles(client: HiveClient) -> None:
    client.register()
    result = client.pay(DEMO_COUNTERPARTY_DID, amount_usdc=0.01)
    assert result["status"] == "settled"
    assert result["txHash"] == "0xabc123"


def test_tools_cover_three_services(client: HiveClient) -> None:
    client.register()
    tools = build_tools(client)
    assert len(tools) == 3
    assert "ALLOW" in tools[0](DID)
    assert "0xabc123" in tools[1](DEMO_COUNTERPARTY_DID, 0.01)
    assert DID in tools[2]()


def test_pay_before_register_raises() -> None:
    fresh = HiveClient(transport=httpx.MockTransport(_handler))
    with pytest.raises(ValueError):
        fresh.pay(DEMO_COUNTERPARTY_DID)
