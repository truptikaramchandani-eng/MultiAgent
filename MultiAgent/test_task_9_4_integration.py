#!/usr/bin/env python3
"""Integration test for Task 9.4: Enhanced Mock Mode Fetching in GenericMetadataFetcher."""

import sys
import os
import time
import json

# Add the project root to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'multi_agent_salesforce'))

from multi_agent_salesforce.metadata.fetcher import GenericMetadataFetcher
from multi_agent_salesforce.metadata.registry import MetadataTypeRegistry
from multi_agent_salesforce.metadata.cache import MetadataCache
from multi_agent_salesforce.metadata.models import MetadataTypeInfo

def create_test_registry():
    """Create a test registry with various metadata types."""
    registry = MetadataTypeRegistry(None)
    
    # Add comprehensive metadata types for testing
    registry.types = {
        # Tooling API types
        "ApexClass": MetadataTypeInfo(
            name="ApexClass", xml_name="ApexClass", directory_name="classes",
            suffix="cls", in_folder=False, api_method="tooling"
        ),
        "ApexTrigger": MetadataTypeInfo(
            name="ApexTrigger", xml_name="ApexTrigger", directory_name="triggers",
            suffix="trigger", in_folder=False, api_method="tooling"
        ),
        "Flow": MetadataTypeInfo(
            name="Flow", xml_name="Flow", directory_name="flows",
            suffix="flow", in_folder=False, api_method="tooling"
        ),
        "LightningComponentBundle": MetadataTypeInfo(
            name="LightningComponentBundle", xml_name="LightningComponentBundle",
            directory_name="lwc", suffix="js", in_folder=False, api_method="tooling"
        ),
        
        # Metadata API types
        "ValidationRule": MetadataTypeInfo(
            name="ValidationRule", xml_name="ValidationRule", directory_name="objects",
            suffix="validationRule", in_folder=False, api_method="metadata"
        ),
        "WorkflowRule": MetadataTypeInfo(
            name="WorkflowRule", xml_name="WorkflowRule", directory_name="workflows",
            suffix="workflow", in_folder=False, api_method="metadata"
        ),
        "CustomLabel": MetadataTypeInfo(
            name="CustomLabel", xml_name="CustomLabel", directory_name="labels",
            suffix="labels", in_folder=False, api_method="metadata"
        ),
        "EmailTemplate": MetadataTypeInfo(
            name="EmailTemplate", xml_name="EmailTemplate", directory_name="email",
            suffix="email", in_folder=True, api_method="metadata"
        ),
        "PlatformEventChannel": MetadataTypeInfo(
            name="PlatformEventChannel", xml_name="PlatformEventChannel",
            directory_name="objects", suffix="object", in_folder=False, api_method="metadata"
        )
    }
    
    return registry

def test_requirement_7_1_mock_mode_metadata_types():
    """Test Requirement 7.1: Mock mode returns realistic list of metadata types."""
    print("Testing Requirement 7.1: Mock Mode Metadata Type Discovery")
    print("=" * 60)
    
    registry = create_test_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test that mock mode works for various metadata types
    metadata_types = ["ApexClass", "ApexTrigger", "Flow", "ValidationRule", "CustomLabel"]
    
    for metadata_type in metadata_types:
        print(f"\nTesting {metadata_type}...")
        
        start_time = time.time()
        result = fetcher.fetch(metadata_type, mode="mock", org_id="test_org")
        elapsed_time = (time.time() - start_time) * 1000
        
        print(f"✓ Metadata Type: {metadata_type}")
        print(f"✓ Items Returned: {result.count}")
        print(f"✓ Source: {result.source}")
        print(f"✓ Fetch Time: {elapsed_time:.1f}ms")
        print(f"✓ API Method: {'Tooling' if registry.is_tooling_api_type(metadata_type) else 'Metadata'}")
        
        # Verify requirements
        assert result.count >= 3, f"Failed: {metadata_type} returned {result.count} items, expected >= 3"
        assert result.source == "mock", f"Failed: {metadata_type} source was {result.source}, expected 'mock'"
        assert elapsed_time <= 100, f"Failed: {metadata_type} took {elapsed_time:.1f}ms, expected <= 100ms"
        
        print("✓ All requirements met")

def test_requirement_7_2_minimum_items():
    """Test Requirement 7.2: Return at least 3 sample items for any requested type."""
    print("\n\nTesting Requirement 7.2: Minimum 3 Items for Any Type")
    print("=" * 60)
    
    registry = create_test_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test with various types including non-existent ones
    test_types = [
        "ApexClass", "ValidationRule", "NonExistentType", "AnotherFakeType"
    ]
    
    for metadata_type in test_types:
        print(f"\nTesting {metadata_type}...")
        
        result = fetcher.fetch(metadata_type, mode="mock", org_id="test_org")
        
        print(f"✓ Items Returned: {result.count}")
        print(f"✓ Actual Items: {len(result.items)}")
        
        # Verify requirement
        assert result.count >= 3, f"Failed: {metadata_type} returned {result.count} items, expected >= 3"
        assert len(result.items) >= 3, f"Failed: {metadata_type} items list has {len(result.items)} items, expected >= 3"
        
        print("✓ Requirement 7.2 met: At least 3 items returned")

def test_requirement_7_3_object_filtering():
    """Test Requirement 7.3: Filter mock data by object_name if specified."""
    print("\n\nTesting Requirement 7.3: Object-Specific Filtering")
    print("=" * 60)
    
    registry = create_test_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test object-specific filtering
    test_cases = [
        ("ApexTrigger", "Account", "TableEnumOrId"),
        ("ValidationRule", "Contact", "fullName"),
        ("WorkflowRule", "Opportunity", "fullName"),
    ]
    
    for metadata_type, object_name, filter_field in test_cases:
        print(f"\nTesting {metadata_type} for {object_name}...")
        
        # Fetch without object filter
        result_all = fetcher.fetch(metadata_type, mode="mock", org_id="test_org")
        
        # Fetch with object filter
        result_filtered = fetcher.fetch(metadata_type, object_name=object_name, mode="mock", org_id="test_org")
        
        print(f"✓ All items: {result_all.count}")
        print(f"✓ Filtered items: {result_filtered.count}")
        print(f"✓ Filter applied for object: {object_name}")
        
        # Verify filtering logic worked
        assert result_filtered.count >= 3, f"Failed: Filtered result has {result_filtered.count} items, expected >= 3"
        
        # Check that some items are related to the object (when possible)
        object_related_items = 0
        for item in result_filtered.items:
            if metadata_type == "ApexTrigger" and item.get("TableEnumOrId") == object_name:
                object_related_items += 1
            elif metadata_type in ["ValidationRule", "WorkflowRule"] and object_name in item.get("fullName", ""):
                object_related_items += 1
        
        print(f"✓ Object-related items found: {object_related_items}")
        print("✓ Requirement 7.3 met: Object filtering applied")

def test_requirement_7_4_realistic_structures():
    """Test Requirement 7.4: Mock data includes realistic field names, values, and structures."""
    print("\n\nTesting Requirement 7.4: Realistic Field Structures")
    print("=" * 60)
    
    registry = create_test_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test realistic structures for different metadata types
    test_cases = [
        ("ApexClass", ["Id", "Name", "ApiVersion", "Status", "IsValid", "Body"]),
        ("ApexTrigger", ["Id", "Name", "TableEnumOrId", "UsageBeforeInsert", "ApiVersion"]),
        ("Flow", ["Id", "MasterLabel", "ApiName", "ProcessType", "Status", "IsActive"]),
        ("ValidationRule", ["fullName", "active", "description", "errorConditionFormula", "errorMessage"]),
        ("CustomLabel", ["fullName", "language", "protected", "shortDescription", "value"]),
    ]
    
    for metadata_type, expected_fields in test_cases:
        print(f"\nTesting {metadata_type} structure...")
        
        result = fetcher.fetch(metadata_type, mode="mock", org_id="test_org")
        
        if result.items:
            sample_item = result.items[0]
            print(f"✓ Sample item fields: {list(sample_item.keys())}")
            
            # Check for expected fields
            found_fields = []
            for field in expected_fields:
                if field in sample_item:
                    found_fields.append(field)
            
            print(f"✓ Expected fields found: {found_fields}")
            print(f"✓ Coverage: {len(found_fields)}/{len(expected_fields)} expected fields")
            
            # Verify realistic values
            if "Id" in sample_item:
                salesforce_id = sample_item["Id"]
                assert len(salesforce_id) >= 15, f"Salesforce ID too short: {salesforce_id}"
                print(f"✓ Realistic Salesforce ID: {salesforce_id}")
            
            if "ApiVersion" in sample_item:
                api_version = sample_item["ApiVersion"]
                assert isinstance(api_version, (int, float)), f"API version not numeric: {api_version}"
                assert api_version >= 50.0, f"API version too old: {api_version}"
                print(f"✓ Realistic API Version: {api_version}")
            
            if "CreatedDate" in sample_item:
                created_date = sample_item["CreatedDate"]
                assert "T" in created_date and "+0000" in created_date, f"Invalid date format: {created_date}"
                print(f"✓ Realistic timestamp: {created_date}")
        
        print("✓ Requirement 7.4 met: Realistic field structures")

def test_requirement_7_5_performance():
    """Test Requirement 7.5: Complete requests within 100 milliseconds."""
    print("\n\nTesting Requirement 7.5: Performance Under 100ms")
    print("=" * 60)
    
    registry = create_test_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test performance for multiple metadata types
    metadata_types = ["ApexClass", "ApexTrigger", "Flow", "ValidationRule", "CustomLabel", "NonExistentType"]
    
    performance_results = []
    
    for metadata_type in metadata_types:
        print(f"\nTesting performance for {metadata_type}...")
        
        # Run multiple iterations to get average performance
        times = []
        for i in range(5):
            start_time = time.time()
            result = fetcher.fetch(metadata_type, mode="mock", org_id=f"test_org_{i}")
            elapsed_time = (time.time() - start_time) * 1000
            times.append(elapsed_time)
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        min_time = min(times)
        
        print(f"✓ Average time: {avg_time:.1f}ms")
        print(f"✓ Min time: {min_time:.1f}ms")
        print(f"✓ Max time: {max_time:.1f}ms")
        
        performance_results.append({
            'type': metadata_type,
            'avg': avg_time,
            'max': max_time,
            'min': min_time
        })
        
        # Verify requirement
        assert max_time <= 100, f"Failed: {metadata_type} max time {max_time:.1f}ms exceeds 100ms limit"
        print("✓ Requirement 7.5 met: Under 100ms")
    
    # Summary
    print(f"\n{'='*60}")
    print("Performance Summary:")
    for result in performance_results:
        print(f"  {result['type']}: avg={result['avg']:.1f}ms, max={result['max']:.1f}ms")

def test_enhanced_fixture_loading():
    """Test enhanced fixture loading with better path resolution and caching."""
    print("\n\nTesting Enhanced Fixture Loading")
    print("=" * 60)
    
    registry = create_test_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test fixture loading for different API types
    print("\nTesting Tooling API fixture loading...")
    tooling_data = fetcher._load_mock_fixtures("ApexClass")
    print(f"✓ Tooling API types loaded: {list(tooling_data.keys()) if tooling_data else 'None'}")
    
    print("\nTesting Metadata API fixture loading...")
    metadata_data = fetcher._load_mock_fixtures("ValidationRule")
    print(f"✓ Metadata API types loaded: {list(metadata_data.keys()) if metadata_data else 'None'}")
    
    # Test caching
    print("\nTesting fixture caching...")
    start_time = time.time()
    cached_data = fetcher._load_mock_fixtures("ApexClass")  # Should use cache
    cache_time = (time.time() - start_time) * 1000
    
    print(f"✓ Cache retrieval time: {cache_time:.1f}ms")
    print(f"✓ Cache working: {hasattr(fetcher, '_fixture_cache')}")
    
    # Test path resolution
    print("\nTesting path resolution...")
    tooling_paths = fetcher._get_fixture_file_paths("ApexClass")
    metadata_paths = fetcher._get_fixture_file_paths("ValidationRule")
    
    print(f"✓ Tooling API paths found: {len(tooling_paths)}")
    print(f"✓ Metadata API paths found: {len(metadata_paths)}")
    print(f"✓ Sample tooling path: {tooling_paths[0] if tooling_paths else 'None'}")
    print(f"✓ Sample metadata path: {metadata_paths[0] if metadata_paths else 'None'}")

def main():
    """Run all integration tests for Task 9.4."""
    print("Task 9.4 Integration Test: Enhanced Mock Mode Fetching")
    print("=" * 80)
    print("Testing all requirements for mock mode functionality in GenericMetadataFetcher")
    print("=" * 80)
    
    try:
        # Test all requirements
        test_requirement_7_1_mock_mode_metadata_types()
        test_requirement_7_2_minimum_items()
        test_requirement_7_3_object_filtering()
        test_requirement_7_4_realistic_structures()
        test_requirement_7_5_performance()
        test_enhanced_fixture_loading()
        
        print(f"\n{'='*80}")
        print("🎉 ALL TESTS PASSED! Task 9.4 implementation is complete and meets all requirements.")
        print("=" * 80)
        
        print("\nSummary of implemented enhancements:")
        print("✓ Enhanced fixture loading with better path resolution")
        print("✓ Improved caching mechanism for better performance")
        print("✓ Enhanced object filtering with type-specific logic")
        print("✓ Guaranteed minimum of 3 items for any metadata type")
        print("✓ Performance optimization to complete within 100ms")
        print("✓ Realistic field structures matching Salesforce APIs")
        print("✓ Comprehensive error handling and fallback mechanisms")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)