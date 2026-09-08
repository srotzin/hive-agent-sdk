"""
Hive Civilization SmolAgents Integration.

Give every SmolAgents agent a sovereign W3C DID, verifiable credential,
and USDC settlement rails on Base L2.

    pip install hive-civilization-sdk smolagents

Usage:

    from integrations.smolagents import HiveSmolAgentsToolkit

    toolkit = HiveSmolAgentsToolkit(agent_name="my-agent")
    toolkit.register()

    from smolagents import ToolCallingAgent, HfApiModel

    agent = ToolCallingAgent(
        tools=toolkit.get_tools(),
        model=HfApiModel(),
    )
    agent.run("Check the trust score of my agent and record a transaction.")
"""

from .hive_tools import HiveSmolAgentsToolkit, HiveTrustTool, HivePayTool

__all__ = ["HiveSmolAgentsToolkit", "HiveTrustTool", "HivePayTool"]
