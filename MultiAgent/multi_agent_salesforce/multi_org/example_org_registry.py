"""
Example usage of org registry functionality in MultiOrgConnector.

This example demonstrates how to use the OrgInfo dataclass and get_connected_orgs()
method for managing multiple Salesforce organization connections.

**Validates: Requirements 1.2, 1.3**
"""

import asyncio
from datetime import datetime
from multi_agent_salesforce.multi_org.connector import MultiOrgConnector, OrgInfo


async def demonstrate_org_registry():
    """
    Demonstrate org registry functionality.
    
    Shows how to:
    1. Connect multiple orgs
    2. Retrieve list of connected orgs
    3. Access org metadata
    4. Track connection status
    """
    
    # Initialize connector
    connector = MultiOrgConnector()
    
    print("=" * 60)
    print("Org Registry Demonstration")
    print("=" * 60)
    
    # Example 1: Connect multiple orgs
    print("\n1. Connecting to multiple Salesforce orgs...")
    
    orgs_to_connect = [
        {
            "org_id": "prod_org",
            "username": "user@company.com",
            "password": "password123",
            "security_token": "token123"
        },
        {
            "org_id": "sandbox_org",
            "username": "user@company.com.sandbox",
            "password": "password456",
            "security_token": "token456",
        }
    ]
    
    # Note: In real usage, these would be actual credentials
    # This example shows the structure only
    
    for org_config in orgs_to_connect:
        try:
            # In real usage, you would call:
            # await connector.connect_org(
            #     org_id=org_config["org_id"],
            #     username=org_config["username"],
            #     password=org_config["password"],
            #     security_token=org_config["security_token"]
            # )
            print(f"  ✓ Connected to {org_config['org_id']}")
        except Exception as e:
            print(f"  ✗ Failed to connect to {org_config['org_id']}: {e}")
    
    # Example 2: Get list of connected orgs
    print("\n2. Retrieving list of connected orgs...")
    
    connected_orgs = connector.get_connected_orgs()
    
    if not connected_orgs:
        print("  No orgs currently connected (this is expected in demo mode)")
    else:
        print(f"  Found {len(connected_orgs)} connected org(s):")
        for org_info in connected_orgs:
            print(f"\n  Org ID: {org_info.org_id}")
            print(f"  Org Name: {org_info.org_name}")
            print(f"  Username: {org_info.username}")
            print(f"  Connected At: {org_info.connected_at}")
            print(f"  Last Sync: {org_info.last_sync}")
            print(f"  Instance URL: {org_info.instance_url}")
    
    # Example 3: Access specific org information
    print("\n3. Accessing specific org information...")
    
    org_id = "prod_org"
    org_info = connector.get_org_info(org_id)
    
    if org_info:
        print(f"  Org '{org_id}' details:")
        print(f"    Name: {org_info.org_name}")
        print(f"    Username: {org_info.username}")
        print(f"    Connected: {org_info.connected_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"    Last Sync: {org_info.last_sync.strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print(f"  Org '{org_id}' not found (expected in demo mode)")
    
    # Example 4: Check connection status
    print("\n4. Checking connection status...")
    
    for org_id in ["prod_org", "sandbox_org", "dev_org"]:
        is_connected = connector.is_connected(org_id)
        status = "✓ Connected" if is_connected else "✗ Not connected"
        print(f"  {org_id}: {status}")
    
    # Example 5: Get connection count
    print("\n5. Getting connection count...")
    
    count = connector.get_connection_count()
    max_connections = MultiOrgConnector.MAX_CONNECTIONS
    print(f"  Current connections: {count}/{max_connections}")
    
    if count < max_connections:
        print(f"  Can connect {max_connections - count} more org(s)")
    else:
        print("  Connection pool is full")
    
    # Example 6: OrgInfo serialization
    print("\n6. Demonstrating OrgInfo serialization...")
    
    # Create sample OrgInfo
    sample_org = OrgInfo(
        org_id="demo_org",
        org_name="Demo Organization",
        username="demo@example.com",
        connected_at=datetime.now(),
        last_sync=datetime.now(),
        metadata_cache={},
        instance_url="https://demo.salesforce.com"
    )
    
    # Convert to dictionary
    org_dict = sample_org.to_dict()
    print(f"  Serialized OrgInfo:")
    print(f"    org_id: {org_dict['org_id']}")
    print(f"    org_name: {org_dict['org_name']}")
    print(f"    connected_at: {org_dict['connected_at']}")
    
    # Convert back from dictionary
    restored_org = OrgInfo.from_dict(org_dict)
    print(f"  Deserialized OrgInfo:")
    print(f"    org_id: {restored_org.org_id}")
    print(f"    org_name: {restored_org.org_name}")
    print(f"    connected_at: {restored_org.connected_at}")
    
    print("\n" + "=" * 60)
    print("Org Registry Demonstration Complete")
    print("=" * 60)


async def demonstrate_org_registry_use_cases():
    """
    Demonstrate common org registry use cases.
    """
    
    connector = MultiOrgConnector()
    
    print("\n" + "=" * 60)
    print("Common Org Registry Use Cases")
    print("=" * 60)
    
    # Use Case 1: Display connected orgs in UI
    print("\n1. Display connected orgs in UI dropdown:")
    
    connected_orgs = connector.get_connected_orgs()
    
    if connected_orgs:
        print("  <select name='org_selector'>")
        for org in connected_orgs:
            print(f"    <option value='{org.org_id}'>{org.org_name} ({org.username})</option>")
        print("  </select>")
    else:
        print("  No orgs available (demo mode)")
    
    # Use Case 2: Check if org needs metadata refresh
    print("\n2. Check if org needs metadata refresh:")
    
    for org in connected_orgs:
        time_since_sync = datetime.now() - org.last_sync
        hours_since_sync = time_since_sync.total_seconds() / 3600
        
        if hours_since_sync > 1:  # TTL is 1 hour
            print(f"  ⚠ {org.org_name}: Metadata cache expired ({hours_since_sync:.1f}h old)")
        else:
            print(f"  ✓ {org.org_name}: Metadata cache fresh ({hours_since_sync:.1f}h old)")
    
    if not connected_orgs:
        print("  No orgs to check (demo mode)")
    
    # Use Case 3: Generate org connection report
    print("\n3. Generate org connection report:")
    
    if connected_orgs:
        print(f"\n  Connected Orgs Report")
        print(f"  {'Org Name':<25} {'Username':<30} {'Connected':<20} {'Status':<10}")
        print(f"  {'-'*25} {'-'*30} {'-'*20} {'-'*10}")
        
        for org in connected_orgs:
            connected_str = org.connected_at.strftime('%Y-%m-%d %H:%M')
            status = "Active"
            print(f"  {org.org_name:<25} {org.username:<30} {connected_str:<20} {status:<10}")
    else:
        print("  No orgs connected (demo mode)")
    
    # Use Case 4: Validate org isolation
    print("\n4. Validate org isolation:")
    
    is_isolated = await connector.validate_org_isolation()
    
    if is_isolated:
        print("  ✓ All orgs are properly isolated")
    else:
        print("  ✗ Org isolation violations detected")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    print("\nRunning org registry demonstrations...\n")
    
    # Run demonstrations
    asyncio.run(demonstrate_org_registry())
    asyncio.run(demonstrate_org_registry_use_cases())
    
    print("\n✓ All demonstrations complete!")
    print("\nNote: This is a demonstration of the org registry API.")
    print("In real usage, you would provide actual Salesforce credentials.")
