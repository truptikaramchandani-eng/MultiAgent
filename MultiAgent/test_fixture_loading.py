#!/usr/bin/env python3
"""
Test script to verify fixture loading and object filtering.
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


class MockRegistry:
    """Mock registry that returns API type info."""
    
    def is_tooling_api_type(self, metadata_type):
        tooling_types = ["ApexClass", "ApexTrigger", "Flow", "LightningComponentBundle"]
        return metadata_type in tooling_types


def test_fixture_loading():
    """Test loading data from fixture files."""
    print("Testing fixture loading...")
    
    # Create mock components
    sf_client = MockSalesforceClient()
    registry = MockRegistry()
    cache = MetadataCache()
    
    # Initialize the fetcher
    fetcher = GenericMetadataFetcher(sf_client, registry, cache)
    
    # Test Tooling API types (should load from mock_tooling_api_responses.json)
    tooling_types = ["ApexClass", "ApexTrigger", "Flow", "LightningComponentBundle"]
    
    for metadata_type in tooling_types:
        print(f"\nTesting {metadata_type} (Tooling API)")
        
        result = fetcher.fetch(metadata_type, None, mode="mock", org_id="test_org")
        
        print(f"  - Returned {result.count} items")
        print(f"  - Source: {result.source}")
        
        if result.items:
            # Check if we got real fixture data (should have more realistic names)
            first_item = result.items[0]
            print(f"  - First item name: {first_item.get('Name', first_item.get('MasterLabel', 'N/A'))}")
            
            # Verify it's not just generic mock data
            if metadata_type == "ApexClass":
                assert "Mock" not in first_item.get('Name', ''), "Should load real fixture data, not generic mock"
            elif metadata_type == "Flow":
                assert "Mock" not in first_item.get('MasterLabel', ''), "Should load real fixture data, not generic mock"
    
    # Test Metadata API types (should load from mock_metadata_api_responses.json)
    metadata_types = ["ValidationRule", "WorkflowRule", "CustomLabel", "EmailTemplate"]
    
    for metadata_type in metadata_types:
        print(f"\nTesting {metadata_type} (Metadata API)")
        
        result = fetcher.fetch(metadata_type, None, mode="mock", org_id="test_org")
        
        print(f"  - Returned {result.count} items")
        print(f"  - Source: {result.source}")
        
        if result.items:
            first_item = result.items[0]
            print(f"  - First item fullName: {first_item.get('fullName', 'N/A')}")
            
            # Verify it's not just generic mock data
            assert "Mock" not in first_item.get('fullName', ''), "Should load real fixture data, not generic mock"
    
    print("\n✅ Fixture loading tests passed!")


def test_object_filtering():
    """Test object-specific filtering."""
    print("\nTesting object filtering...")
    
    # Create mock components
    sf_client = MockSalesforceClient()
    registry = MockRegistry()
    cache = MetadataCache()
    
    # Initialize the fetcher
    fetcher = GenericMetadataFetcher(sf_client, registry, cache)
    
    # Test ApexTrigger filtering by TableEnumOrId
    print("\nTesting ApexTrigger filtering for Account")
    result = fetcher.fetch("ApexTrigger", "Account", mode="mock", org_id="test_org")
    
    if result.items:
        for item in result.items:
            table_enum = item.get('TableEnumOrId')
            print(f"  - Trigger: {item.get('Name')}, TableEnumOrId: {table_enum}")
            # Should either be Account or be a generated mock item
            assert table_enum == "Account" or "Mock" in item.get('Name', ''), f"Expected Account trigger, got {table_enum}"
    
    # Test ValidationRule filtering by fullName prefix
    print("\nTesting ValidationRule filtering for Contact")
    result = fetcher.fetch("ValidationRule", "Contact", mode="mock", org_id="test_org")
    
    if result.items:
        for item in result.items:
            full_name = item.get('fullName', '')
            print(f"  - Rule: {full_name}")
            # Should either start with Contact. or be a generated mock item
            assert full_name.startswith("Contact.") or "Mock" in full_name, f"Expected Contact rule, got {full_name}"
    
    print("\n✅ Object filtering tests passed!")


if __name__ == "__main__":
    test_fixture_loading()
    test_object_filtering()