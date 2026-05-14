"""
Example usage of MultiOrgConnector for managing multiple Salesforce organizations.

This script demonstrates:
- Connecting to multiple Salesforce orgs
- Fetching metadata with org tagging
- Testing connections
- Managing connection pool
- Reconnecting to orgs
"""

import asyncio
from multi_agent_salesforce.multi_org import (
    MultiOrgConnector,
    ConnectionError,
    ConnectionPoolFullError
)


async def main():
    """Demonstrate MultiOrgConnector usage."""
    
    # Initialize connector
    connector = MultiOrgConnector()
    
    print("=== Multi-Org Connector Example ===\n")
    
    # Example 1: Connect to first org
    print("1. Connecting to first Salesforce org...")
    try:
        await connector.connect_org(
            org_id="production_org",
            username="user@example.com",
            password="YourPassword123",
            security_token="YourSecurityToken",
            domain="login"  # Use 'test' for sandbox
        )
        print("✓ Connected to production_org\n")
    except ConnectionError as e:
        print(f"✗ Connection failed: {e}\n")
    
    # Example 2: Connect to multiple orgs
    print("2. Connecting to additional orgs...")
    orgs_to_connect = [
        ("sandbox_org", "sandbox@example.com", "SandboxPass123", "SandboxToken", "test"),
        ("dev_org", "dev@example.com", "DevPass123", "DevToken", "test"),
    ]
    
    for org_id, username, password, token, domain in orgs_to_connect:
        try:
            await connector.connect_org(org_id, username, password, token, domain)
            print(f"✓ Connected to {org_id}")
        except ConnectionError as e:
            print(f"✗ Failed to connect to {org_id}: {e}")
    
    print()
    
    # Example 3: List connected orgs
    print("3. Listing connected organizations...")
    connected_orgs = connector.get_connected_orgs()
    print(f"Total connected orgs: {connector.get_connection_count()}")
    for org in connected_orgs:
        print(f"  - {org.org_id}: {org.org_name} ({org.username})")
    print()
    
    # Example 4: Test connection
    print("4. Testing connection to production_org...")
    is_valid = await connector.test_connection("production_org")
    print(f"Connection valid: {is_valid}\n")
    
    # Example 5: Fetch metadata with org tagging
    print("5. Fetching metadata from production_org...")
    try:
        metadata = await connector.fetch_metadata("production_org")
        print(f"✓ Fetched metadata for org: {metadata['org_id']}")
        print(f"  Org name: {metadata['org_name']}")
        print(f"  Object count: {metadata['object_count']}")
        print(f"  Sample objects: {[obj['name'] for obj in metadata['objects'][:5]]}")
    except ConnectionError as e:
        print(f"✗ Failed to fetch metadata: {e}")
    print()
    
    # Example 6: Connection pool limit
    print("6. Testing connection pool limit (max 5 orgs)...")
    try:
        # Try to connect 6th org (should fail)
        await connector.connect_org(
            org_id="sixth_org",
            username="sixth@example.com",
            password="SixthPass123",
            security_token="SixthToken"
        )
    except ConnectionPoolFullError as e:
        print(f"✓ Pool limit enforced: {e}")
    print()
    
    # Example 7: Disconnect and reconnect
    print("7. Disconnecting and reconnecting to sandbox_org...")
    await connector.disconnect_org("sandbox_org")
    print(f"✓ Disconnected. Connected orgs: {connector.get_connection_count()}")
    
    try:
        await connector.reconnect_org("sandbox_org")
        print(f"✓ Reconnected. Connected orgs: {connector.get_connection_count()}")
    except ConnectionError as e:
        print(f"✗ Reconnection failed: {e}")
    print()
    
    # Example 8: Get Salesforce client for direct API calls
    print("8. Getting Salesforce client for direct API access...")
    sf_client = connector.get_salesforce_client("production_org")
    if sf_client:
        print("✓ Got Salesforce client")
        print(f"  Instance URL: {sf_client.sf_instance}")
        # You can now use sf_client for direct Salesforce API calls
        # Example: result = sf_client.query("SELECT Id, Name FROM Account LIMIT 5")
    print()
    
    # Example 9: Cleanup - disconnect all orgs
    print("9. Cleaning up - disconnecting all orgs...")
    for org in connector.get_connected_orgs():
        await connector.disconnect_org(org.org_id)
        print(f"✓ Disconnected {org.org_id}")
    
    print(f"\nFinal connected orgs: {connector.get_connection_count()}")
    print("\n=== Example Complete ===")


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
