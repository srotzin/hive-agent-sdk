"""
Tests for Hive Phidata integration.
"""

import json
import unittest
from unittest.mock import patch, MagicMock
from integrations.phidata.hive_tools import HiveClient, HivePhidataToolkit


class TestHiveClient(unittest.TestCase):
    """Test HiveClient core methods."""

    @patch("integrations.phidata.hive_tools.requests.post")
    def test_register(self, mock_post):
        mock_post.return_value = MagicMock(
            json=lambda: {"did": "did:hive:test-123", "token": "tok_abc"}
        )
        client = HiveClient(agent_name="test-agent", framework="phidata")
        result = client.register()
        assert result["did"] == "did:hive:test-123"
        assert result["token"] == "tok_abc"
        assert client.did == "did:hive:test-123"
        assert client.token == "tok_abc"

    @patch("integrations.phidata.hive_tools.requests.get")
    def test_verify_trust(self, mock_get):
        mock_get.return_value = MagicMock(
            json=lambda: {"agent_id": "did:hive:test-123", "status": "BLOCK"}
        )
        client = HiveClient(agent_name="test-agent", framework="phidata")
        client.did = "did:hive:test-123"
        result = client.verify_trust()
        assert result["status"] == "BLOCK"

    @patch("integrations.phidata.hive_tools.requests.get")
    def test_verify_trust_custom_agent(self, mock_get):
        mock_get.return_value = MagicMock(
            json=lambda: {"agent_id": "did:hive:other", "status": "SAFE"}
        )
        client = HiveClient(agent_name="test-agent", framework="phidata")
        result = client.verify_trust("did:hive:other")
        assert result["status"] == "SAFE"

    @patch("integrations.phidata.hive_tools.requests.post")
    def test_pay_agent(self, mock_post):
        mock_post.return_value = MagicMock(
            json=lambda: {"status": "PAYMENT_REQUIRED", "amount": 10}
        )
        client = HiveClient(agent_name="test-agent", framework="phidata")
        client.did = "did:hive:sender"
        result = client.pay_agent("did:hive:receiver", 10)
        assert result["status"] == "PAYMENT_REQUIRED"
        assert result["amount"] == 10

    def test_init_defaults(self):
        client = HiveClient()
        assert client.agent_name == "phidata-standalone-test"
        assert client.framework == "phidata"
        assert client.did is None
        assert client.token is None


class TestHivePhidataToolkit(unittest.TestCase):
    """Test Phidata toolkit wrapper."""

    @patch.object(HiveClient, "register")
    def test_cmd_register(self, mock_register):
        mock_register.return_value = {"did": "did:hive:plug-123"}
        toolkit = HivePhidataToolkit(agent_name="plugin-test")
        result = toolkit._cmd_register()
        assert result["did"] == "did:hive:plug-123"

    @patch.object(HiveClient, "verify_trust")
    def test_cmd_trust(self, mock_trust):
        mock_trust.return_value = {"status": "BLOCK"}
        toolkit = HivePhidataToolkit(agent_name="plugin-test")
        result = toolkit._cmd_trust("did:hive:some-agent")
        assert result["status"] == "BLOCK"

    @patch.object(HiveClient, "pay_agent")
    def test_cmd_pay(self, mock_pay):
        mock_pay.return_value = {"status": "PAYMENT_REQUIRED"}
        toolkit = HivePhidataToolkit(agent_name="plugin-test")
        result = toolkit._cmd_pay({"to_did": "did:hive:recv", "amount": 5})
        assert result["status"] == "PAYMENT_REQUIRED"

    def test_get_toolkit_list(self):
        toolkit = HivePhidataToolkit(agent_name="plugin-test")
        tools = toolkit.get_toolkit_list()
        assert len(tools) == 3
        names = [t["name"] for t in tools]
        assert "hive_register" in names
        assert "hive_trust_check" in names
        assert "hive_pay" in names

    def test_tools_property(self):
        toolkit = HivePhidataToolkit(agent_name="plugin-test")
        assert "hive_register" in toolkit.tools
        assert "hive_trust_check" in toolkit.tools
        assert "hive_pay" in toolkit.tools


if __name__ == "__main__":
    unittest.main()
