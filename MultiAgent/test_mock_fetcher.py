#!/usr/bin/env python3
"""
Simple test script to verify the mock mode fetching implementation.
"""

import sys
import os
import json
import time

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'multi_agent_salesforce'))

from metadata.fetcher import GenericMetadataFetcher
from metadata.registry import MetadataTypeRegistry
from metadata.cache import MetadataCache


class MockSalesforceClient:
    """Mock Salesforce client for testing."""
    pass


def test_mock_fetching():
    """Test the mock mode fetching functionality."""
    print("Testing mock mode fetching...")
    
    # Create mock components
    sf_client = MockSalesforceClient()
    registry = MetadataTypeRegistry(sf_client)
    cache = MetadataCache()
    
    # Initialize the fetcher
    fetcher = GenericMetadataFetcher(sf_client, registry, cache)
    
    # Test cases
    test_cases = [
        ("ApexClass", None),
        ("ApexTrigger", "Account"),
        ("Flow", None),
        ("ValidationRule", "Contact"),
        ("WorkflowRule", "Opportunity"),
        ("CustomLabel", None),
        ("EmailTemplate", None),
        ("PlatformEventChannel", None),
        ("UnknownType", None),  # Test fallback
    ]
    
    for metadata_type, object_name in test_cases:
        print(f"\nTesting {metadata_type}" + (f" for {object_name}" if object_name else ""))
        
        start_time = time.time()
        result = fetcher.fetch(metadata_type, object_name, mode="mock", org_id="test_org")
        elapsed_time = (time.time() - start_time) * 1000
        
        print(f"  - Returned {result.count} items")
        print(f"  - Source: {result.source}")
        print(f"  - Fetch time: {result.fetch_time_ms}ms (actual: {elapsed_time:.1f}ms)")
        print(f"  - Error: {result.error}")
        
        # Verify requirements
        assert result.count >= 3, f"Should return at least 3 items, got {result.count}"
        assert result.fetch_time_ms < 100, f"Should complete within 100ms, took {result.fetch_time_ms}ms"
        assert result.source == "mock", f"Source should be 'mock', got '{result.source}'"
        assert result.error is None, f"Should not have errors, got: {result.error}"
        
        # Show sample item
        if result.items:
            print(f"  - Sample item keys: {list(result.items[0].keys())}")
    
    print("\n✅ All mock fetching tests passed!")


if __name__ == "__main__":
    test_mock_fetching()