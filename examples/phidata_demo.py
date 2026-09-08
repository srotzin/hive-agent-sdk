"""Demo: Using Hive tools from Phidata."""

from integrations.phidata.hive_tools import HivePhidataToolkit


def main():
    toolkit = HivePhidataToolkit(agent_name="demo-phidata-agent")

    # List available tools
    print("Available tools:")
    for tool in toolkit.get_toolkit_list():
        print(f"  {tool['name']}: {tool['description']}")

    # Register
    print("\n--- Registering on HiveGate ---")
    reg = toolkit._cmd_register()
    print(f"DID: {reg.get('did', 'N/A')}")

    # Check trust
    print("\n--- Checking trust status ---")
    trust = toolkit._cmd_trust(reg.get("did", ""))
    print(f"Status: {trust.get('status', 'N/A')}")

    # Pay
    print("\n--- Recording a payment ---")
    pay = toolkit._cmd_pay({"to_did": "did:hive:recipient-1", "amount": 10})
    print(f"Result: {pay}")


if __name__ == "__main__":
    main()
