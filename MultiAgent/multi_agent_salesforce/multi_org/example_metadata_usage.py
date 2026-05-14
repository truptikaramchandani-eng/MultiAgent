"""
Example usage of enhanced metadata fetching with MetadataCacheManager.

This example demonstrates:
1. Fetching detailed metadata (objects, fields, relationships)
2. Using incremental refresh
3. Validating org isolation
4. Working with metadata cache

**Validates: Requirements 1.4, 1.5, 1.7**
"""

import asyncio
from multi_agent_salesforce.multi_org import (
    MultiOrgConnector,
    MetadataCacheManager,
    OrgIsolationError
)


async def main():
    """Demonstrate enhanced metadata fetching capabilities."""
    
    # Initialize connector
    connector = MultiOrgConnector()
    
    print("=" * 80)
    print("Enhanced Metadata Fetching Example")
    print("=" * 80)
    
    # Example 1: Connect to org
    print("\n1. Connecting to Salesforce org...")
    try:
        await connector.connect_org(
            org_id="prod_org",
            username="user@example.com",
            password="YourPassword123",
            security_token="YourSecurityToken"
        )
        print("✓ Connected successfully")
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        return
    
    # Example 2: Fetch detailed metadata (first time - full fetch)
    print("\n2. Fetching detailed metadata (full fetch)...")
    try:
        metadata = await connector.fetch_metadata(
            org_id="prod_org",
            force_refresh=True,
            incremental=False
        )
        
        print(f"✓ Fetched metadata for org: {metadata['org_id']}")
        print(f"  - Organization: {metadata['org_name']}")
        print(f"  - Total objects: {metadata['object_count']}")
        print(f"  - Fetched at: {metadata['fetched_at']}")
        
        # Show details for first object
        if metadata['objects']:
            first_obj = metadata['objects'][0]
            print(f"\n  Example object: {first_obj['name']}")
            print(f"    - Label: {first_obj['label']}")
            print(f"    - Fields: {len(first_obj['fields'])}")
            print(f"    - Relationships: {len(first_obj['relationships'])}")
            
            # Show first few fields
            print(f"\n    First 3 fields:")
            for field in first_obj['fields'][:3]:
                print(f"      - {field['name']} ({field['type']}): {field['label']}")
            
            # Show relationships
            if first_obj['relationships']:
                print(f"\n    Relationships:")
                for rel in first_obj['relationships'][:3]:
                    print(f"      - {rel['name']} -> {rel['childObject']}")
    
    except Exception as e:
        print(f"✗ Metadata fetch failed: {e}")
        return
    
    # Example 3: Use cached metadata (fast)
    print("\n3. Retrieving metadata from cache...")
    try:
        cached_metadata = await connector.fetch_metadata(
            org_id="prod_org",
            force_refresh=False  # Use cache
        )
        print(f"✓ Retrieved from cache (fast!)")
        print(f"  - Cache age: {cached_metadata['fetched_at']}")
    except Exception as e:
        print(f"✗ Cache retrieval failed: {e}")
    
    # Example 4: Incremental refresh (only fetch changed objects)
    print("\n4. Performing incremental refresh...")
    try:
        metadata = await connector.fetch_metadata(
            org_id="prod_org",
            force_refresh=True,
            incremental=True  # Only fetch changed objects
        )
        print(f"✓ Incremental refresh completed")
        print(f"  - Objects in cache: {metadata['object_count']}")
    except Exception as e:
        print(f"✗ Incremental refresh failed: {e}")
    
    # Example 5: Fetch specific objects only
    print("\n5. Fetching specific objects...")
    try:
        metadata = await connector.fetch_metadata(
            org_id="prod_org",
            force_refresh=True,
            object_names=["Account", "Contact", "Opportunity"]
        )
        print(f"✓ Fetched specific objects")
        print(f"  - Objects fetched: {metadata['object_count']}")
    except Exception as e:
        print(f"✗ Specific object fetch failed: {e}")
    
    # Example 6: Validate org isolation
    print("\n6. Validating org isolation...")
    try:
        is_isolated = await connector.validate_org_isolation()
        if is_isolated:
            print("✓ Org isolation validated - no data leakage detected")
        else:
            print("✗ Org isolation violation detected!")
    except Exception as e:
        print(f"✗ Validation failed: {e}")
    
    # Example 7: Get cache statistics
    print("\n7. Getting cache statistics...")
    try:
        stats = await connector.get_cache_stats()
        print(f"✓ Cache statistics:")
        print(f"  - Memory cache count: {stats['memory_cache_count']}")
        print(f"  - Disk cache count: {stats['disk_cache_count']}")
        
        for org_stats in stats['orgs']:
            print(f"\n  Org: {org_stats['org_id']}")
            print(f"    - Name: {org_stats['org_name']}")
            print(f"    - Objects: {org_stats['object_count']}")
            print(f"    - Fetched: {org_stats['fetched_at']}")
            print(f"    - Expires: {org_stats['expires_at']}")
            print(f"    - Expired: {org_stats['is_expired']}")
    except Exception as e:
        print(f"✗ Stats retrieval failed: {e}")
    
    # Example 8: Working with MetadataCacheManager directly
    print("\n8. Working with MetadataCacheManager directly...")
    try:
        cache_manager = connector.metadata_cache_manager
        
        # Get cache for org
        cache = await cache_manager.get_cache("prod_org")
        if cache:
            print(f"✓ Retrieved cache directly")
            print(f"  - Org: {cache.org_id}")
            print(f"  - Objects: {len(cache.objects)}")
            print(f"  - Expired: {cache.is_expired()}")
            
            # Get object names
            object_names = cache.get_object_names()
            print(f"  - Object names: {', '.join(list(object_names)[:5])}...")
        else:
            print("  No cache found")
    except Exception as e:
        print(f"✗ Direct cache access failed: {e}")
    
    # Example 9: Invalidate cache
    print("\n9. Invalidating cache...")
    try:
        result = await connector.metadata_cache_manager.invalidate_cache("prod_org")
        if result:
            print("✓ Cache invalidated successfully")
        else:
            print("  No cache to invalidate")
    except Exception as e:
        print(f"✗ Cache invalidation failed: {e}")
    
    # Cleanup
    print("\n10. Disconnecting...")
    await connector.disconnect_org("prod_org")
    print("✓ Disconnected")
    
    print("\n" + "=" * 80)
    print("Example completed!")
    print("=" * 80)


async def demonstrate_multi_org_isolation():
    """Demonstrate org isolation with multiple orgs."""
    
    print("\n" + "=" * 80)
    print("Multi-Org Isolation Example")
    print("=" * 80)
    
    connector = MultiOrgConnector()
    
    # Connect to multiple orgs
    print("\n1. Connecting to multiple orgs...")
    
    orgs = [
        {
            "org_id": "prod_org",
            "username": "prod@example.com",
            "password": "ProdPass123",
            "token": "ProdToken"
        },
        {
            "org_id": "sandbox_org",
            "username": "sandbox@example.com",
            "password": "SandboxPass123",
            "token": "SandboxToken"
        }
    ]
    
    for org in orgs:
        try:
            await connector.connect_org(
                org_id=org["org_id"],
                username=org["username"],
                password=org["password"],
                security_token=org["token"]
            )
            print(f"✓ Connected to {org['org_id']}")
        except Exception as e:
            print(f"✗ Failed to connect to {org['org_id']}: {e}")
    
    # Fetch metadata for each org
    print("\n2. Fetching metadata for each org...")
    for org in orgs:
        try:
            metadata = await connector.fetch_metadata(org["org_id"])
            print(f"✓ Fetched metadata for {org['org_id']}")
            print(f"  - Tagged with org_id: {metadata['org_id']}")
            print(f"  - Objects: {metadata['object_count']}")
        except Exception as e:
            print(f"✗ Failed to fetch metadata for {org['org_id']}: {e}")
    
    # Validate org isolation
    print("\n3. Validating org isolation...")
    is_isolated = await connector.validate_org_isolation()
    if is_isolated:
        print("✓ All orgs properly isolated - no data leakage")
    else:
        print("✗ Org isolation violation detected!")
    
    # Show that each org has separate cache
    print("\n4. Verifying separate caches...")
    stats = await connector.get_cache_stats()
    print(f"Total cached orgs: {len(stats['orgs'])}")
    for org_stats in stats['orgs']:
        print(f"  - {org_stats['org_id']}: {org_stats['object_count']} objects")
    
    # Cleanup
    print("\n5. Disconnecting all orgs...")
    for org in orgs:
        await connector.disconnect_org(org["org_id"])
    print("✓ All orgs disconnected")
    
    print("\n" + "=" * 80)


async def demonstrate_incremental_refresh():
    """Demonstrate incremental refresh capability."""
    
    print("\n" + "=" * 80)
    print("Incremental Refresh Example")
    print("=" * 80)
    
    connector = MultiOrgConnector()
    
    # Connect
    print("\n1. Connecting to org...")
    try:
        await connector.connect_org(
            org_id="test_org",
            username="user@example.com",
            password="Password123",
            security_token="Token123"
        )
        print("✓ Connected")
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        return
    
    # Initial full fetch
    print("\n2. Initial full metadata fetch...")
    try:
        metadata1 = await connector.fetch_metadata(
            org_id="test_org",
            force_refresh=True,
            incremental=False
        )
        print(f"✓ Full fetch completed: {metadata1['object_count']} objects")
    except Exception as e:
        print(f"✗ Full fetch failed: {e}")
        return
    
    # Simulate time passing and changes in Salesforce
    print("\n3. Simulating changes in Salesforce...")
    print("  (In real scenario, objects/fields would be added/modified)")
    
    # Incremental refresh
    print("\n4. Incremental refresh (only fetch changed objects)...")
    try:
        metadata2 = await connector.fetch_metadata(
            org_id="test_org",
            force_refresh=True,
            incremental=True  # Only fetch changed
        )
        print(f"✓ Incremental refresh completed")
        print(f"  - Objects in cache: {metadata2['object_count']}")
        print(f"  - This was much faster than full fetch!")
    except Exception as e:
        print(f"✗ Incremental refresh failed: {e}")
    
    # Cleanup
    await connector.disconnect_org("test_org")
    print("\n✓ Disconnected")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    print("\nNOTE: This example requires valid Salesforce credentials.")
    print("Update the credentials in the code before running.\n")
    
    # Run main example
    asyncio.run(main())
    
    # Uncomment to run other examples:
    # asyncio.run(demonstrate_multi_org_isolation())
    # asyncio.run(demonstrate_incremental_refresh())
