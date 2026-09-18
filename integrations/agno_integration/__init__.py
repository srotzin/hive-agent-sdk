"""
Hive Civilization Agno Integration.

Give every Agno agent a sovereign W3C DID, verifiable credential,
and USDC settlement rails on Base L2.

    pip install hive-civilization-sdk agno httpx

Usage:

    from integrations.agno import HiveAgnoToolkit

    toolkit = HiveAgnoToolkit(agent_name="my-agno-agent")
    toolkit.register()

    from agno.agent import Agent

    agent = Agent(
        name="Hive Agent",
        tools=toolkit.get_tools(),
        instructions="You are a Hive-registered agent with sovereign identity.",
    )
    agent.print_response("Check my trust score and register another agent.")
"""

from .hive_tools import HiveAgnoToolkit, HiveTrustTool, HivePayTool, HiveRegisterTool

__all__ = ["HiveAgnoToolkit", "HiveTrustTool", "HivePayTool", "HiveRegisterTool"]
