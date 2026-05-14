"""Test for GenericMetadataFetcher Tooling API implementation."""

import pytest
from unittest.mock import Mock, patch
from multi_agent_salesforce.metadata.fetcher import GenericMetadataFetcher
from multi_agent_salesforce.metadata.registry import MetadataTypeRegistry
from multi_agent_salesforce.metadata.cache import MetadataCache


class TestGenericMetadataFetcherToolingAPI:
    """Test the Tooling API implementation in GenericMetadataFetcher."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_sf_client = Mock()
        self.mock_sf_client.base_url = "https://test.salesforce.com/"
        self.mock_sf_client.api_version = "58.0"
        
        self.mock_registry = Mock(spec=MetadataTypeRegistry)
        self.mock_cache = Mock(spec=MetadataCache)
        
        self.fetcher = GenericMetadataFetcher(
            sf_client=self.mock_sf_client,
            registry=self.mock_registry,
            cache=self.mock_cache
        )
    
    def test_fetch_tooling_api_basic_query(self):
        """Test basic Tooling API query construction."""
        # Mock the query response
        mock_response = {
            'records': [
                {
                    'Id': '01p000000000001AAA',
                    'Name': 'TestClass',
                    'ApiVersion': 58.0,
                    'attributes': {'type': 'ApexClass', 'url': '/services/data/v58.0/tooling/sobjects/ApexClass/01p000000000001AAA'}
                }
            ]
        }
        self.mock_sf_client.query.return_value = mock_response
        
        # Call the method
        result = self.fetcher._fetch_tooling_api('ApexClass', None)
        
        # Verify the query was constructed correctly
        expected_query = "SELECT FIELDS(ALL) FROM ApexClass LIMIT 200"
        self.mock_sf_client.query.assert_called_once_with(expected_query)
        
        # Verify the result
        assert len(result) == 1
        assert result[0]['Id'] == '01p000000000001AAA'
        assert result[0]['Name'] == 'TestClass'
        assert 'attributes' not in result[0]  # Should be cleaned up
    
    def test_fetch_tooling_api_with_object_scope_apex_trigger(self):
        """Test Tooling API query with object scope for ApexTrigger."""
        mock_response = {
            'records': [
                {
                    'Id': '01q000000000001AAA',
                    'Name': 'AccountTrigger',
                    'TableEnumOrId': 'Account',
                    'attributes': {'type': 'ApexTrigger'}
                }
            ]
        }
        self.mock_sf_client.query.return_value = mock_response
        
        # Call the method with object scope
        result = self.fetcher._fetch_tooling_api('ApexTrigger', 'Account')
        
        # Verify the query includes WHERE clause
        expected_query = "SELECT FIELDS(ALL) FROM ApexTrigger WHERE TableEnumOrId = 'Account' LIMIT 200"
        self.mock_sf_client.query.assert_called_once_with(expected_query)
        
        # Verify the result
        assert len(result) == 1
        assert result[0]['TableEnumOrId'] == 'Account'
    
    def test_fetch_tooling_api_authentication_error(self):
        """Test handling of authentication errors."""
        self.mock_sf_client.query.side_effect = Exception("INVALID_LOGIN: Invalid username, password, security token; or user locked out.")
        
        with pytest.raises(ValueError) as exc_info:
            self.fetcher._fetch_tooling_api('ApexClass', None)
        
        assert "Authentication failed" in str(exc_info.value)
        assert "Test Connection" in str(exc_info.value)
    
    def test_fetch_tooling_api_rate_limit_error(self):
        """Test handling of rate limit errors."""
        self.mock_sf_client.query.side_effect = Exception("REQUEST_LIMIT_EXCEEDED: TotalRequests Limit exceeded.")
        
        with pytest.raises(ValueError) as exc_info:
            self.fetcher._fetch_tooling_api('ApexClass', None)
        
        assert "API rate limit exceeded" in str(exc_info.value)
    
    def test_fetch_tooling_api_invalid_type_error(self):
        """Test handling of invalid metadata type errors."""
        self.mock_sf_client.query.side_effect = Exception("INVALID_TYPE: sObject type 'InvalidType' is not supported.")
        
        with pytest.raises(ValueError) as exc_info:
            self.fetcher._fetch_tooling_api('InvalidType', None)
        
        assert "not available in the Tooling API" in str(exc_info.value)
    
    def test_fetch_tooling_api_no_sf_client(self):
        """Test error when no Salesforce client is available."""
        fetcher = GenericMetadataFetcher(None, self.mock_registry, self.mock_cache)
        
        with pytest.raises(ValueError) as exc_info:
            fetcher._fetch_tooling_api('ApexClass', None)
        
        assert "Salesforce client not available" in str(exc_info.value)
    
    @patch('threading.Thread')
    def test_fetch_tooling_api_timeout_handling(self, mock_thread_class):
        """Test timeout handling for API calls."""
        # Mock thread that doesn't complete within timeout
        mock_thread = Mock()
        mock_thread.is_alive.return_value = True  # Thread still running after timeout
        mock_thread_class.return_value = mock_thread
        
        with pytest.raises(ValueError) as exc_info:
            self.fetcher._fetch_tooling_api('ApexClass', None)
        
        assert "timed out after 5 seconds" in str(exc_info.value)
    
    def test_fetch_tooling_api_empty_response(self):
        """Test handling of empty API response."""
        mock_response = {'records': []}
        self.mock_sf_client.query.return_value = mock_response
        
        result = self.fetcher._fetch_tooling_api('ApexClass', None)
        
        assert result == []
    
    def test_fetch_tooling_api_object_scope_validation_rule(self):
        """Test object scope for ValidationRule type."""
        mock_response = {
            'records': [
                {
                    'Id': '03d000000000001AAA',
                    'ValidationName': 'TestRule',
                    'EntityDefinition': {'QualifiedApiName': 'Account'},
                    'attributes': {'type': 'ValidationRule'}
                }
            ]
        }
        self.mock_sf_client.query.return_value = mock_response
        
        result = self.fetcher._fetch_tooling_api('ValidationRule', 'Account')
        
        expected_query = "SELECT FIELDS(ALL) FROM ValidationRule WHERE EntityDefinition.QualifiedApiName = 'Account' LIMIT 200"
        self.mock_sf_client.query.assert_called_once_with(expected_query)
        
        assert len(result) == 1