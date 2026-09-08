"""Demo: Using Hive tools from AutoGPT."""

from integrations.autogpt.hive_tools import HiveAutoGPTPlugin


def main():
    plugin = HiveAutoGPTPlugin(agent_name="demo-autogpt-agent")

    # List available commands
    print("Available commands:")
    for cmd in plugin.get_command_list():
        print(f"  {cmd['name']}: {cmd['description']}")

    # Register
    print("\n--- Registering on HiveGate ---")
    reg = plugin._cmd_register()
    print(f"DID: {reg.get('did', 'N/A')}")

    # Check trust
    print("\n--- Checking trust status ---")
    trust = plugin._cmd_trust(reg.get("did", ""))
    print(f"Status: {trust.get('status', 'N/A')}")

    # Pay
    print("\n--- Recording a payment ---")
    pay = plugin._cmd_pay({"to_did": "did:hive:recipient-1", "amount": 10})
    print(f"Result: {pay}")


if __name__ == "__main__":
    main()
