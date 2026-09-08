"""
Hive Civilization Semantic Kernel Integration.

Give every Semantic Kernel agent a sovereign W3C DID, verifiable credential,
and USDC settlement rails on Base L2.

    pip install hive-civilization-sdk semantic-kernel

Usage:

    from integrations.semantic_kernel import HiveSemanticKernelToolkit

    toolkit = HiveSemanticKernelToolkit(agent_name="my-agent")
    toolkit.register()

    from semantic_kernel import Kernel

    kernel = Kernel()
    kernel.add_plugin(toolkit.get_plugin(), plugin_name="hive")

    # Use with any Semantic Kernel agent / chat completion
"""

from .hive_tools import HiveKernelPlugin, HiveSemanticKernelToolkit

__all__ = ["HiveKernelPlugin", "HiveSemanticKernelToolkit"]
