#!/usr/bin/env python3
"""Test script for enhanced mock mode fetching in GenericMetadataFetcher."""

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

def create_mock_registry():
    """Create a mock registry for testing."""
    registry = MetadataTypeRegistry(None)
    
    # Add some test metadata types
    registry.types = {
        "ApexClass": MetadataTypeInfo(
            name="ApexClass",
            xml_name="ApexClass",
            directory_name="classes",
            suffix="cls",
            in_folder=False,
            api_method="tooling"
        ),
        "ApexTrigger": MetadataTypeInfo(
            name="ApexTrigger",
            xml_name="ApexTrigger",
            directory_name="triggers",
            suffix="trigger",
            in_folder=False,
            api_method="tooling"
        ),
        "Flow": MetadataTypeInfo(
            name="Flow",
            xml_name="Flow",
            directory_name="flows",
            suffix="flow",
            in_folder=False,
            api_method="tooling"
        ),
        "ValidationRule": MetadataTypeInfo(
            name="ValidationRule",
            xml_name="ValidationRule",
            directory_name="objects",
            suffix="validationRule",
            in_folder=False,
            api_method="metadata"
        ),
        "CustomLabel": MetadataTypeInfo(
            name="CustomLabel",
            xml_name="CustomLabel",
            directory_name="labels",
            suffix="labels",
            in_folder=False,
            api_method="metadata"
        )
    }
    
    return registry

def test_mock_fetching():
    """Test the enhanced mock fetching functionality."""
    print("Testing Enhanced Mock Mode Fetching")
    print("=" * 50)
    
    # Create test components
    registry = create_mock_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test cases
    test_cases = [
        # (metadata_type, object_name, description)
        ("ApexClass", None, "All Apex Classes"),
        ("ApexTrigger", "Account", "Account Triggers"),
        ("Flow", None, "All Flows"),
        ("ValidationRule", "Contact", "Contact Validation Rules"),
        ("CustomLabel", None, "All Custom Labels"),
        ("NonExistentType", None, "Non-existent metadata type"),
    ]
    
    for metadata_type, object_name, description in test_cases:
        print(f"\nTest: {description}")
        print(f"Metadata Type: {metadata_type}")
        print(f"Object Name: {object_name}")
        
        start_time = time.time()
        
        try:
            result = fetcher.fetch(
                metadata_type=metadata_type,
                object_name=object_name,
                mode="mock",
                org_id="test_org"
            )
            
            elapsed_time = (time.time() - start_time) * 1000
            
            print(f"✓ Success: {result.count} items returned")
            print(f"✓ Source: {result.source}")
            print(f"✓ Fetch time: {elapsed_time:.1f}ms")
            print(f"✓ Performance: {'PASS' if elapsed_time < 100 else 'FAIL'} (< 100ms)")
            print(f"✓ Item count: {'PASS' if result.count >= 3 else 'FAIL'} (>= 3 items)")
            
            if result.items:
                print(f"✓ Sample item keys: {list(result.items[0].keys())}")
            
            if result.error:
                print(f"⚠ Error: {result.error}")
                
        except Exception as e:
            elapsed_time = (time.time() - start_time) * 1000
            print(f"✗ Failed: {e}")
            print(f"✗ Fetch time: {elapsed_time:.1f}ms")
    
    print(f"\n{'=' * 50}")
    print("Mock fetching tests completed")

def test_fixture_loading():
    """Test fixture file loading."""
    print("\nTesting Fixture Loading")
    print("=" * 30)
    
    registry = create_mock_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Test fixture loading for different types
    for metadata_type in ["ApexClass", "ValidationRule"]:
        print(f"\nTesting fixture loading for {metadata_type}")
        
        try:
            mock_data = fetcher._load_mock_fixtures(metadata_type)
            
            if mock_data:
                print(f"✓ Loaded fixture data")
                print(f"✓ Available types: {list(mock_data.keys())}")
                
                if metadata_type in mock_data:
                    items = mock_data[metadata_type]
                    print(f"✓ {metadata_type} items: {len(items)}")
                    if items:
                        print(f"✓ Sample item: {list(items[0].keys())}")
                else:
                    print(f"⚠ {metadata_type} not found in fixture data")
            else:
                print(f"⚠ No fixture data loaded")
                
        except Exception as e:
            print(f"✗ Error loading fixtures: {e}")

def test_object_filtering():
    """Test object-specific filtering."""
    print("\nTesting Object Filtering")
    print("=" * 30)
    
    registry = create_mock_registry()
    cache = MetadataCache()
    fetcher = GenericMetadataFetcher(None, registry, cache)
    
    # Create sample items for testing
    sample_items = [
        {"TableEnumOrId": "Account", "Name": "AccountTrigger"},
        {"TableEnumOrId": "Contact", "Name": "ContactTrigger"},
        {"fullName": "Account.TestRule", "description": "Account validation"},
        {"fullName": "Contact.EmailRule", "description": "Contact email validation"},
    ]
    
    # Test filtering
    test_cases = [
        ("ApexTrigger", "Account", sample_items[:2]),
        ("ValidationRule", "Contact", sample_items[2:]),
    ]
    
    for metadata_type, object_name, items in test_cases:
        print(f"\nTesting {metadata_type} filtering for {object_name}")
        
        try:
            filtered = fetcher._filter_mock_items_by_object(items, object_name, metadata_type)
            print(f"✓ Original items: {len(items)}")
            print(f"✓ Filtered items: {len(filtered)}")
            
            if filtered:
                print(f"✓ Sample filtered item: {filtered[0]}")
            
        except Exception as e:
            print(f"✗ Error filtering items: {e}")

if __name__ == "__main__":
    test_mock_fetching()
    test_fixture_loading()
    test_object_filtering()