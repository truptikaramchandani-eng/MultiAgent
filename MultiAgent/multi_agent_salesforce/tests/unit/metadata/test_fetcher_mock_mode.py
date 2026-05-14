"""Unit tests for GenericMetadataFetcher mock mode functionality."""

import unittest
from unittest.mock import Mock, patch, mock_open
import json
import time
import os
from typing import Dict, List, Any

from multi_agent_salesforce.metadata.fetcher import GenericMetadataFetcher
from multi_agent_salesforce.metadata.registry import MetadataTypeRegistry
from multi_agent_salesforce.metadata.cache import MetadataCache
from multi_agent_salesforce.metadata.models import MetadataTypeInfo, MetadataFetchResult


class TestGenericMetadataFetcherMockMode(unittest.TestCase):
    """Test cases for GenericMetadataFetcher mock mode functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.registry = Mock(spec=MetadataTypeRegistry)
        self.cache = Mock(spec=MetadataCache)
        self.fetcher = GenericMetadataFetcher(None, self.registry, self.cache)
        
        # Mock registry responses
        self.registry.is_tooling_api_type.side_effect = lambda t: t in [
            "ApexClass", "ApexTrigger", "Flow", "LightningComponentBundle"
        ]
        
        # Mock cache responses
        self.cache.generate_cache_key.return_value = "test_cache_key"
        self.cache.get.return_value = None  # No cache hit by default
        
        # Sample mock data
        self.sample_tooling_data = {
            "ApexClass": [
                {
                    "Id": "01p000000000001AAA",
                    "Name": "TestClass1",
                    "ApiVersion": 58.0,
                    "Status": "Active",
                    "IsValid": True
                },
                {
                    "Id": "01p000000000002AAA", 
                    "Name": "TestClass2",
                    "ApiVersion": 58.0,
                    "Status": "Active",
                    "IsValid": True
                },
                {
                    "Id": "01p000000000003AAA",
                    "Name": "TestClass3", 
                    "ApiVersion": 58.0,
                    "Status": "Active",
                    "IsValid": True
                }
            ],
            "ApexTrigger": [
                {
                    "Id": "01q000000000001AAA",
                    "Name": "AccountTrigger",
                    "TableEnumOrId": "Account",
                    "ApiVersion": 58.0,
                    "Status": "Active"
                },
                {
                    "Id": "01q000000000002AAA",
                    "Name": "ContactTrigger", 
                    "TableEnumOrId": "Contact",
                    "ApiVersion": 58.0,
                    "Status": "Active"
                }
            ]
        }
        
        self.sample_metadata_data = {
            "ValidationRule": [
                {
                    "fullName": "Account.TestRule1",
                    "active": True,
                    "description": "Test validation rule 1"
                },
                {
                    "fullName": "Contact.TestRule2",
                    "active": True, 
                    "description": "Test validation rule 2"
                },
                {
                    "fullName": "Opportunity.TestRule3",
                    "active": True,
                    "description": "Test validation rule 3"
                }
            ]
        }
    
    def test_fetch_mock_mode_basic(self):
        """Test basic mock mode fetching."""
        # Mock file loading
        with patch.object(self.fetcher, '_load_mock_fixtures') as mock_load:
            mock_load.return_value = self.sample_tooling_data
            
            result = self.fetcher.fetch("ApexClass", mode="mock", org_id="test_org")
            
            self.assertIsInstance(result, MetadataFetchResult)
            self.assertEqual(result.metadata_type, "ApexClass")
            self.assertEqual(result.source, "mock")
            self.assertGreaterEqual(result.count, 3)  # Requirement 7.2: at least 3 items
            self.assertLessEqual(result.fetch_time_ms, 100)  # Requirement 7.5: under 100ms
            self.assertIsNone(result.error)
            self.assertGreater(len(result.items), 0)
    
    def test_fetch_mock_mode_with_object_filtering(self):
        """Test mock mode with object-specific filtering."""
        with patch.object(self.fetcher, '_load_mock_fixtures') as mock_load:
            mock_load.return_value = self.sample_tooling_data
            
            result = self.fetcher.fetch("ApexTrigger", object_name="Account", mode="mock", org_id="test_org")
            
            self.assertEqual(result.metadata_type, "ApexTrigger")
            self.assertEqual(result.source, "mock")
            self.assertGreaterEqual(result.count, 3)  # Requirement 7.2: at least 3 items
            self.assertLessEqual(result.fetch_time_ms, 100)  # Requirement 7.5: under 100ms
            
            # Check that filtering was applied (should have Account-related items)
            account_items = [item for item in result.items if item.get('TableEnumOrId') == 'Account']
            self.assertGreater(len(account_items), 0)
    
    def test_fetch_mock_mode_performance_requirement(self):
        """Test that mock mode completes within 100ms (Requirement 7.5)."""
        with patch.object(self.fetcher, '_load_mock_fixtures') as mock_load:
            mock_load.return_value = self.sample_tooling_data
            
            start_time = time.time()
            result = self.fetcher.fetch("ApexClass", mode="mock", org_id="test_org")
            elapsed_time = (time.time() - start_time) * 1000
            
            self.assertLessEqual(elapsed_time, 100)  # Requirement 7.5
            self.assertLessEqual(result.fetch_time_ms, 100)
    
    def test_fetch_mock_mode_minimum_items_requirement(self):
        """Test that mock mode returns at least 3 items (Requirement 7.2)."""
        # Test with empty fixture data
        with patch.object(self.fetcher, '_load_mock_fixtures') as mock_load:
            mock_load.return_value = {}
            
            result = self.fetcher.fetch("UnknownType", mode="mock", org_id="test_org")
            
            self.assertGreaterEqual(result.count, 3)  # Requirement 7.2
            self.assertEqual(len(result.items), 3)
    
    def test_load_mock_fixtures_caching(self):
        """Test that fixture loading uses caching for performance."""
        mock_data = self.sample_tooling_data
        
        with patch('builtins.open', mock_open(read_data=json.dumps(mock_data))):
            with patch('os.path.exists', return_value=True):
                # First call should load from file
                result1 = self.fetcher._load_mock_fixtures("ApexClass")
                
                # Second call should use cache
                result2 = self.fetcher._load_mock_fixtures("ApexClass")
                
                self.assertEqual(result1, result2)
                self.assertTrue(hasattr(self.fetcher, '_fixture_cache'))
                self.assertIn('mock_fixtures_ApexClass', self.fetcher._fixture_cache)
    
    def test_get_fixture_file_paths(self):
        """Test fixture file path resolution."""
        # Test Tooling API type
        paths = self.fetcher._get_fixture_file_paths("ApexClass")
        self.assertIsInstance(paths, list)
        self.assertGreater(len(paths), 0)
        self.assertTrue(all("mock_tooling_api_responses.json" in path for path in paths))
        
        # Test Metadata API type
        paths = self.fetcher._get_fixture_file_paths("ValidationRule")
        self.assertIsInstance(paths, list)
        self.assertGreater(len(paths), 0)
        self.assertTrue(all("mock_metadata_api_responses.json" in path for path in paths))
    
    def test_filter_mock_items_by_object_apex_trigger(self):
        """Test object filtering for ApexTrigger metadata type."""
        items = self.sample_tooling_data["ApexTrigger"]
        
        filtered = self.fetcher._filter_mock_items_by_object(items, "Account", "ApexTrigger")
        
        self.assertGreater(len(filtered), 0)
        account_items = [item for item in filtered if item.get('TableEnumOrId') == 'Account']
        self.assertGreater(len(account_items), 0)
    
    def test_filter_mock_items_by_object_validation_rule(self):
        """Test object filtering for ValidationRule metadata type."""
        items = self.sample_metadata_data["ValidationRule"]
        
        filtered = self.fetcher._filter_mock_items_by_object(items, "Contact", "ValidationRule")
        
        self.assertGreater(len(filtered), 0)
        contact_items = [item for item in filtered if item.get('fullName', '').startswith('Contact.')]
        self.assertGreater(len(contact_items), 0)
    
    def test_filter_mock_items_by_object_no_matches(self):
        """Test object filtering when no matches are found."""
        items = self.sample_tooling_data["ApexTrigger"]
        
        # Filter for non-existent object
        filtered = self.fetcher._filter_mock_items_by_object(items, "NonExistentObject", "ApexTrigger")
        
        # Should return all items when no specific matches found
        self.assertEqual(len(filtered), len(items))
    
    def test_generate_generic_mock_items(self):
        """Test generation of generic mock items."""
        items = self.fetcher._generate_generic_mock_items("ApexClass", None, 3)
        
        self.assertEqual(len(items), 3)
        for item in items:
            self.assertIn("Id", item)
            self.assertIn("Name", item)
            self.assertIn("CreatedDate", item)
            self.assertIn("LastModifiedDate", item)
    
    def test_generate_generic_mock_items_with_object_scope(self):
        """Test generation of generic mock items with object scope."""
        items = self.fetcher._generate_generic_mock_items("ApexTrigger", "Account", 2)
        
        self.assertEqual(len(items), 2)
        for item in items:
            self.assertEqual(item.get("TableEnumOrId"), "Account")
            self.assertIn("Account", item.get("Name", ""))
    
    def test_fetch_mock_mode_error_handling(self):
        """Test error handling in mock mode."""
        # Mock an exception during fixture loading
        with patch.object(self.fetcher, '_load_mock_fixtures') as mock_load:
            mock_load.side_effect = Exception("Test error")
            
            result = self.fetcher.fetch("ApexClass", mode="mock", org_id="test_org")
            
            # Should still return at least 3 items even on error (Requirement 7.2)
            self.assertGreaterEqual(result.count, 3)
            self.assertEqual(result.source, "mock")
            self.assertIsNone(result.error)  # Error should be handled gracefully
    
    def test_fetch_mock_mode_cache_integration(self):
        """Test mock mode integration with caching."""
        with patch.object(self.fetcher, '_load_mock_fixtures') as mock_load:
            mock_load.return_value = self.sample_tooling_data
            
            # First call should cache the result
            result1 = self.fetcher.fetch("ApexClass", mode="mock", org_id="test_org")
            
            # Verify cache.set was called
            self.cache.set.assert_called_once()
            
            # Mock cache hit for second call
            self.cache.get.return_value = result1.items
            
            result2 = self.fetcher.fetch("ApexClass", mode="mock", org_id="test_org")
            
            # Second call should use cache
            self.assertEqual(result2.source, "cache")
    
    def test_fetch_mock_mode_realistic_field_structures(self):
        """Test that mock data includes realistic field structures (Requirement 7.4)."""
        with patch.object(self.fetcher, '_load_mock_fixtures') as mock_load:
            mock_load.return_value = self.sample_tooling_data
            
            result = self.fetcher.fetch("ApexClass", mode="mock", org_id="test_org")
            
            # Check that items have realistic Salesforce field structures
            for item in result.items:
                # Should have Salesforce ID format
                if "Id" in item:
                    self.assertTrue(len(item["Id"]) >= 15)  # Salesforce IDs are 15-18 chars
                
                # Should have API version
                if "ApiVersion" in item:
                    self.assertIsInstance(item["ApiVersion"], (int, float))
                
                # Should have timestamps in proper format
                if "CreatedDate" in item:
                    self.assertIn("T", item["CreatedDate"])  # ISO format
                    self.assertTrue(item["CreatedDate"].endswith("+0000"))


if __name__ == '__main__':
    unittest.main()