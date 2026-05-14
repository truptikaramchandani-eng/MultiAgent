#!/usr/bin/env python3
"""
Test script to verify performance requirements.
"""

import sys
import os
import time

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'multi_agent_salesforce'))

from metadata.fetcher import GenericMetadataFetcher
from metadata.registry import MetadataTypeRegistry
from metadata.cache import MetadataCache


class MockSalesforceClient:
    """Mock Salesforce client for testing."""
    pass


class MockRegistry:
    """Mock registry that returns API type info."""
    
    def is_tooling_api_type(self, metadata_type):
        tooling_types = ["ApexClass", "ApexTrigger", "Flow", "LightningComponentBundle"]
        return metadata_type in tooling_types


def test_performance():
    """Test that mock mode completes within 100ms requirement."""
    print("Testing performance requirements...")
    
    # Create mock components
    sf_client = MockSalesforceClient()
    registry = MockRegistry()
    cache = MetadataCache()
    
    # Initialize the fetcher
    fetcher = GenericMetadataFetcher(sf_client, registry, cache)
    
    # Test multiple metadata types
    test_cases = [
        ("ApexClass", None),
        ("ApexTrigger", "Account"),
        ("Flow", None),
        ("ValidationRule", "Contact"),
        ("WorkflowRule", "Opportunity"),
        ("CustomLabel", None),
        ("EmailTemplate", None),
        ("PlatformEventChannel", None),
        ("UnknownType", None),
    ]
    
    all_times = []
    
    for metadata_type, object_name in test_cases:
        # Run multiple iterations to get average
        times = []
        for i in range(5):
            start_time = time.time()
            result = fetcher.fetch(metadata_type, object_name, mode="mock", org_id=f"test_org_{i}")
            elapsed_time = (time.time() - start_time) * 1000
            times.append(elapsed_time)
            
            # Verify basic requirements
            assert result.count >= 3, f"Should return at least 3 items, got {result.count}"
            assert result.source == "mock", f"Source should be 'mock', got '{result.source}'"
            assert result.error is None, f"Should not have errors, got: {result.error}"
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        min_time = min(times)
        
        print(f"{metadata_type:20} | Avg: {avg_time:5.1f}ms | Min: {min_time:5.1f}ms | Max: {max_time:5.1f}ms")
        
        # Verify performance requirement (100ms)
        assert max_time < 100, f"{metadata_type} took {max_time:.1f}ms, exceeding 100ms requirement"
        
        all_times.extend(times)
    
    overall_avg = sum(all_times) / len(all_times)
    overall_max = max(all_times)
    
    print(f"\nOverall Performance:")
    print(f"  Average time: {overall_avg:.1f}ms")
    print(f"  Maximum time: {overall_max:.1f}ms")
    print(f"  Total tests: {len(all_times)}")
    
    # Verify overall performance
    assert overall_max < 100, f"Maximum time {overall_max:.1f}ms exceeds 100ms requirement"
    assert overall_avg < 50, f"Average time {overall_avg:.1f}ms should be well under 100ms"
    
    print("\n✅ All performance tests passed!")


if __name__ == "__main__":
    test_performance()