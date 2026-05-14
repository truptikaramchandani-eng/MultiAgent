"""
Unit tests for Multi-Org Salesforce Connector.

Tests cover:
- Connection establishment and authentication
- Connection pool management (max 5 orgs)
- Metadata fetching and caching
- Org identifier tagging
- Connection validation
- Error handling and descriptive messages
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from simple_salesforce import SalesforceAuthenticationFailed

from multi_agent_salesforce.multi_org.connector import (
    MultiOrgConnector,
    OrgInfo,
    ConnectionError,
    ConnectionPoolFullError
)
from multi_agent_salesforce.multi_org.auth_helper import (
    AuthHelper,
    CredentialValidationError
)


class TestOrgInfo:
    """Test suite for OrgInfo data model."""
    
    def test_org_info_creation(self):
        """Test creating OrgInfo instance."""
        now = datetime.now()
        org_info = OrgInfo(
            org_id="test_org",
            org_name="Test Organization",
            username="user@example.com",
            connected_at=now,
            last_sync=now,
            metadata_cache={},
            instance_url="https://test.salesforce.com"
        )
        
        assert org_info.org_id == "test_org"
        assert org_info.org_name == "Test Organization"
        assert org_info.username == "user@example.com"
    
    def test_org_info_to_dict(self):
        """Test converting OrgInfo to dictionary."""
        now = datetime.now()
        org_info = OrgInfo(
            org_id="test_org",
            org_name="Test Org",
            username="user@example.com",
            connected_at=now,
            last_sync=now,
            metadata_cache={"key": "value"},
            instance_url="https://test.salesforce.com"
        )
        
        data = org_info.to_dict()
        
        assert data['org_id'] == "test_org"
        assert data['org_name'] == "Test Org"
        assert isinstance(data['connected_at'], str)
        assert isinstance(data['last_sync'], str)
    
    def test_org_info_from_dict(self):
        """Test creating OrgInfo from dictionary."""
        now = datetime.now()
        data = {
            'org_id': 'test_org',
            'org_name': 'Test Org',
            'username': 'user@example.com',
            'connected_at': now.isoformat(),
            'last_sync': now.isoformat(),
            'metadata_cache': {},
            'instance_url': 'https://test.salesforce.com'
        }
        
        org_info = OrgInfo.from_dict(data)
        
        assert org_info.org_id == "test_org"
        assert isinstance(org_info.connected_at, datetime)
        assert isinstance(org_info.last_sync, datetime)


class TestMultiOrgConnector:
    """Test suite for MultiOrgConnector class."""
    
    @pytest.fixture
    def temp_cache_dir(self, tmp_path):
        """Create temporary cache directory."""
        return tmp_path / "cache"
    
    @pytest.fixture
    def temp_credentials_file(self, tmp_path):
        """Create temporary credentials file."""
        return tmp_path / "test_credentials.enc"
    
    @pytest.fixture
    def auth_helper(self, temp_credentials_file):
        """Create AuthHelper instance for testing."""
        return AuthHelper(
            credentials_file=temp_credentials_file,
            master_key="test_master_key_12345"
        )
    
    @pytest.fixture
    def connector(self, auth_helper, temp_cache_dir):
        """Create MultiOrgConnector instance for testing."""
        return MultiOrgConnector(
            auth_helper=auth_helper,
            cache_dir=temp_cache_dir
        )
    
    @pytest.fixture
    def mock_salesforce(self):
        """Create mock Salesforce client."""
        mock_sf = Mock()
        mock_sf.sf_instance = "https://test.salesforce.com"
        mock_sf.query = Mock(return_value={
            'records': [{'Id': '00D000000000001', 'Name': 'Test Organization'}]
        })
        mock_sf.describe = Mock(return_value={
            'sobjects': [
                {
                    'name': 'Account',
                    'label': 'Account',
                    'custom': False,
                    'queryable': True,
                    'createable': True,
                    'updateable': True,
                    'deletable': True
                },
                {
                    'name': 'Contact',
                    'label': 'Contact',
                    'custom': False,
                    'queryable': True,
                    'createable': True,
                    'updateable': True,
                    'deletable': True
                }
            ]
        })
        
        # Mock detailed object describe for Account
        mock_account = Mock()
        mock_account.describe = Mock(return_value={
            'fields': [
                {
                    'name': 'Id',
                    'label': 'Account ID',
                    'type': 'id',
                    'length': 18,
                    'nillable': False,
                    'unique': True,
                    'custom': False,
                    'referenceTo': []
                },
                {
                    'name': 'Name',
                    'label': 'Account Name',
                    'type': 'string',
                    'length': 255,
                    'nillable': False,
                    'unique': False,
                    'custom': False,
                    'referenceTo': []
                }
            ],
            'childRelationships': [
                {
                    'relationshipName': 'Contacts',
                    'childSObject': 'Contact',
                    'field': 'AccountId',
                    'cascadeDelete': False
                }
            ]
        })
        
        # Mock detailed object describe for Contact
        mock_contact = Mock()
        mock_contact.describe = Mock(return_value={
            'fields': [
                {
                    'name': 'Id',
                    'label': 'Contact ID',
                    'type': 'id',
                    'length': 18,
                    'nillable': False,
                    'unique': True,
                    'custom': False,
                    'referenceTo': []
                },
                {
                    'name': 'FirstName',
                    'label': 'First Name',
                    'type': 'string',
                    'length': 40,
                    'nillable': True,
                    'unique': False,
                    'custom': False,
                    'referenceTo': []
                },
                {
                    'name': 'AccountId',
                    'label': 'Account ID',
                    'type': 'reference',
                    'length': 18,
                    'nillable': True,
                    'unique': False,
                    'custom': False,
                    'referenceTo': ['Account']
                }
            ],
            'childRelationships': []
        })
        
        # Set up object access
        mock_sf.Account = mock_account
        mock_sf.Contact = mock_contact
        
        return mock_sf
    
    @pytest.mark.asyncio
    async def test_connect_org_success(self, connector, mock_salesforce):
        """Test successful connection to Salesforce org."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            result = await connector.connect_org(
                org_id="test_org_001",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        assert result is True
        assert connector.is_connected("test_org_001")
        assert connector.get_connection_count() == 1
    
    @pytest.mark.asyncio
    async def test_connect_org_stores_credentials(self, connector, mock_salesforce):
        """Test that connection stores encrypted credentials."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_002",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        # Verify credentials are stored
        stored_orgs = connector.auth_helper.list_stored_orgs()
        assert "test_org_002" in stored_orgs
    
    @pytest.mark.asyncio
    async def test_connect_org_creates_org_info(self, connector, mock_salesforce):
        """Test that connection creates OrgInfo."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_003",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        org_info = connector.get_org_info("test_org_003")
        assert org_info is not None
        assert org_info.org_id == "test_org_003"
        assert org_info.org_name == "Test Organization"
        assert org_info.username == "user@example.com"
    
    @pytest.mark.asyncio
    async def test_connect_multiple_orgs(self, connector, mock_salesforce):
        """Test connecting multiple organizations."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            for i in range(3):
                await connector.connect_org(
                    org_id=f"org_{i}",
                    username=f"user{i}@example.com",
                    password="SecurePassword123",
                    security_token="ABC123TOKEN"
                )
        
        assert connector.get_connection_count() == 3
        connected_orgs = connector.get_connected_orgs()
        assert len(connected_orgs) == 3
    
    @pytest.mark.asyncio
    async def test_connect_org_pool_limit(self, connector, mock_salesforce):
        """Test that connection pool enforces maximum of 5 orgs."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            # Connect 5 orgs (should succeed)
            for i in range(5):
                await connector.connect_org(
                    org_id=f"org_{i}",
                    username=f"user{i}@example.com",
                    password="SecurePassword123",
                    security_token="ABC123TOKEN"
                )
            
            # Try to connect 6th org (should fail)
            with pytest.raises(ConnectionPoolFullError, match="Connection pool full"):
                await connector.connect_org(
                    org_id="org_6",
                    username="user6@example.com",
                    password="SecurePassword123",
                    security_token="ABC123TOKEN"
                )
    
    @pytest.mark.asyncio
    async def test_connect_org_invalid_credentials(self, connector):
        """Test connection with invalid credentials."""
        with pytest.raises(ConnectionError, match="Invalid credentials"):
            await connector.connect_org(
                org_id="test_org",
                username="invalid",  # No @ symbol
                password="short",  # Too short
                security_token=""  # Empty
            )
    
    @pytest.mark.asyncio
    async def test_connect_org_authentication_failed(self, connector):
        """Test connection when Salesforce authentication fails."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce') as mock_sf_class:
            mock_sf_class.side_effect = SalesforceAuthenticationFailed("INVALID_LOGIN", "Invalid username or password")
            
            with pytest.raises(ConnectionError, match="Authentication failed"):
                await connector.connect_org(
                    org_id="test_org",
                    username="user@example.com",
                    password="WrongPassword123",
                    security_token="ABC123TOKEN"
                )
    
    @pytest.mark.asyncio
    async def test_disconnect_org(self, connector, mock_salesforce):
        """Test disconnecting from an organization."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_disconnect",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        result = await connector.disconnect_org("test_org_disconnect")
        
        assert result is True
        assert not connector.is_connected("test_org_disconnect")
        assert connector.get_connection_count() == 0
    
    @pytest.mark.asyncio
    async def test_disconnect_org_removes_credentials(self, connector, mock_salesforce):
        """Test that disconnection removes stored credentials."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_creds",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        await connector.disconnect_org("test_org_creds")
        
        # Verify credentials are removed
        stored_orgs = connector.auth_helper.list_stored_orgs()
        assert "test_org_creds" not in stored_orgs
    
    @pytest.mark.asyncio
    async def test_disconnect_nonexistent_org(self, connector):
        """Test disconnecting from non-existent org returns False."""
        result = await connector.disconnect_org("nonexistent_org")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_test_connection_success(self, connector, mock_salesforce):
        """Test connection validation for connected org."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_validate",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        result = await connector.test_connection("test_org_validate")
        assert result is True
    
    @pytest.mark.asyncio
    async def test_test_connection_not_connected(self, connector):
        """Test connection validation for non-connected org."""
        result = await connector.test_connection("nonexistent_org")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_test_connection_failed(self, connector, mock_salesforce):
        """Test connection validation when query fails."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_fail",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        # Make query fail
        mock_salesforce.query = Mock(side_effect=Exception("Connection lost"))
        
        result = await connector.test_connection("test_org_fail")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_fetch_metadata(self, connector, mock_salesforce):
        """Test fetching metadata from Salesforce org."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_metadata",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        metadata = await connector.fetch_metadata("test_org_metadata")
        
        # Verify metadata structure
        assert metadata['org_id'] == "test_org_metadata"
        assert metadata['org_name'] == "Test Organization"
        assert 'fetched_at' in metadata
        assert 'objects' in metadata
        assert len(metadata['objects']) == 2
        assert metadata['object_count'] == 2
    
    @pytest.mark.asyncio
    async def test_fetch_metadata_tags_with_org_id(self, connector, mock_salesforce):
        """Test that fetched metadata is tagged with org identifier."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_tag",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        metadata = await connector.fetch_metadata("test_org_tag")
        
        # Requirement 1.3: Tag all data with source org identifier
        assert 'org_id' in metadata
        assert metadata['org_id'] == "test_org_tag"
    
    @pytest.mark.asyncio
    async def test_fetch_metadata_not_connected(self, connector):
        """Test fetching metadata from non-connected org raises error."""
        with pytest.raises(ConnectionError, match="not connected"):
            await connector.fetch_metadata("nonexistent_org")
    
    @pytest.mark.asyncio
    async def test_fetch_metadata_caching(self, connector, mock_salesforce, temp_cache_dir):
        """Test that metadata is cached to disk."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_cache",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        await connector.fetch_metadata("test_org_cache")
        
        # Verify cache file exists
        cache_file = temp_cache_dir / "test_org_cache.json"
        assert cache_file.exists()
        
        # Verify cache content
        with open(cache_file, 'r') as f:
            cached_data = json.load(f)
            assert cached_data['org_id'] == "test_org_cache"
    
    @pytest.mark.asyncio
    async def test_fetch_metadata_uses_cache(self, connector, mock_salesforce, temp_cache_dir):
        """Test that metadata is loaded from cache on subsequent calls."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_cache_use",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        # First call - fetches from Salesforce
        metadata1 = await connector.fetch_metadata("test_org_cache_use")
        call_count_1 = mock_salesforce.describe.call_count
        
        # Second call - should use cache
        metadata2 = await connector.fetch_metadata("test_org_cache_use")
        call_count_2 = mock_salesforce.describe.call_count
        
        # Verify cache was used (no additional API call)
        assert call_count_2 == call_count_1
        assert metadata1['org_id'] == metadata2['org_id']
    
    @pytest.mark.asyncio
    async def test_fetch_metadata_force_refresh(self, connector, mock_salesforce):
        """Test force refresh bypasses cache."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_refresh",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        # First call
        await connector.fetch_metadata("test_org_refresh")
        call_count_1 = mock_salesforce.describe.call_count
        
        # Force refresh
        await connector.fetch_metadata("test_org_refresh", force_refresh=True)
        call_count_2 = mock_salesforce.describe.call_count
        
        # Verify API was called again
        assert call_count_2 > call_count_1
    
    @pytest.mark.asyncio
    async def test_get_connected_orgs(self, connector, mock_salesforce):
        """Test getting list of connected organizations."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="org_1",
                username="user1@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
            await connector.connect_org(
                org_id="org_2",
                username="user2@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
        
        connected_orgs = connector.get_connected_orgs()
        
        assert len(connected_orgs) == 2
        org_ids = [org.org_id for org in connected_orgs]
        assert "org_1" in org_ids
        assert "org_2" in org_ids
    
    @pytest.mark.asyncio
    async def test_reconnect_org(self, connector, mock_salesforce):
        """Test reconnecting to org using stored credentials."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            # Initial connection
            await connector.connect_org(
                org_id="test_org_reconnect",
                username="user@example.com",
                password="SecurePassword123",
                security_token="ABC123TOKEN"
            )
            
            # Manually remove from connection pool (simulating disconnection without deleting credentials)
            del connector._connections["test_org_reconnect"]
            del connector._org_info["test_org_reconnect"]
            
            # Reconnect using stored credentials
            result = await connector.reconnect_org("test_org_reconnect")
        
        assert result is True
        assert connector.is_connected("test_org_reconnect")
    
    @pytest.mark.asyncio
    async def test_reconnect_org_no_credentials(self, connector):
        """Test reconnecting to org without stored credentials fails."""
        with pytest.raises(ConnectionError, match="No stored credentials"):
            await connector.reconnect_org("nonexistent_org")
    
    def test_get_salesforce_client(self, connector, mock_salesforce):
        """Test getting Salesforce client for connected org."""
        # Manually add connection for testing
        connector._connections["test_org"] = mock_salesforce
        
        client = connector.get_salesforce_client("test_org")
        assert client is mock_salesforce
    
    def test_get_salesforce_client_not_connected(self, connector):
        """Test getting Salesforce client for non-connected org returns None."""
        client = connector.get_salesforce_client("nonexistent_org")
        assert client is None
    
    @pytest.mark.asyncio
    async def test_concurrent_connections(self, connector, mock_salesforce):
        """Test connecting multiple orgs concurrently."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            # Create concurrent connection tasks
            tasks = [
                connector.connect_org(
                    org_id=f"concurrent_org_{i}",
                    username=f"user{i}@example.com",
                    password="SecurePassword123",
                    security_token="ABC123TOKEN"
                )
                for i in range(3)
            ]
            
            results = await asyncio.gather(*tasks)
        
        assert all(results)
        assert connector.get_connection_count() == 3
    
    @pytest.mark.asyncio
    async def test_error_message_does_not_expose_credentials(self, connector):
        """Test that error messages do not expose credentials."""
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce') as mock_sf_class:
            mock_sf_class.side_effect = Exception("Login failed with password: SecretPass123")
            
            try:
                await connector.connect_org(
                    org_id="test_org",
                    username="user@example.com",
                    password="SecretPass123",
                    security_token="ABC123TOKEN"
                )
            except ConnectionError as e:
                error_message = str(e)
                # Verify password is not in error message
                assert "SecretPass123" not in error_message
                assert "test_org" in error_message
    
    @pytest.mark.asyncio
    async def test_org_isolation_metadata_separation(self, connector, mock_salesforce):
        """
        Test org isolation: metadata from one org doesn't leak to another.
        
        **Validates: Requirement 1.5** - Org isolation
        """
        # Create two different mock Salesforce clients with different metadata
        mock_sf_org1 = Mock()
        mock_sf_org1.sf_instance = "https://org1.salesforce.com"
        mock_sf_org1.query = Mock(return_value={
            'records': [{'Id': '00D000000000001', 'Name': 'Organization 1'}]
        })
        mock_sf_org1.describe = Mock(return_value={
            'sobjects': [
                {
                    'name': 'CustomObject1__c',
                    'label': 'Custom Object 1',
                    'custom': True,
                    'queryable': True,
                    'createable': True,
                    'updateable': True,
                    'deletable': True
                }
            ]
        })
        
        mock_custom1 = Mock()
        mock_custom1.describe = Mock(return_value={
            'fields': [
                {
                    'name': 'Id',
                    'label': 'Record ID',
                    'type': 'id',
                    'length': 18,
                    'nillable': False,
                    'unique': True,
                    'custom': False,
                    'referenceTo': []
                }
            ],
            'childRelationships': []
        })
        mock_sf_org1.CustomObject1__c = mock_custom1
        
        mock_sf_org2 = Mock()
        mock_sf_org2.sf_instance = "https://org2.salesforce.com"
        mock_sf_org2.query = Mock(return_value={
            'records': [{'Id': '00D000000000002', 'Name': 'Organization 2'}]
        })
        mock_sf_org2.describe = Mock(return_value={
            'sobjects': [
                {
                    'name': 'CustomObject2__c',
                    'label': 'Custom Object 2',
                    'custom': True,
                    'queryable': True,
                    'createable': True,
                    'updateable': True,
                    'deletable': True
                }
            ]
        })
        
        mock_custom2 = Mock()
        mock_custom2.describe = Mock(return_value={
            'fields': [
                {
                    'name': 'Id',
                    'label': 'Record ID',
                    'type': 'id',
                    'length': 18,
                    'nillable': False,
                    'unique': True,
                    'custom': False,
                    'referenceTo': []
                }
            ],
            'childRelationships': []
        })
        mock_sf_org2.CustomObject2__c = mock_custom2
        
        # Connect to both orgs with different mock clients
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce') as mock_sf_class:
            # First connection returns org1 client
            mock_sf_class.return_value = mock_sf_org1
            await connector.connect_org(
                org_id="org_1",
                username="user1@example.com",
                password="Password123",
                security_token="TOKEN1"
            )
            
            # Second connection returns org2 client
            mock_sf_class.return_value = mock_sf_org2
            await connector.connect_org(
                org_id="org_2",
                username="user2@example.com",
                password="Password456",
                security_token="TOKEN2"
            )
        
        # Fetch metadata for both orgs
        metadata_org1 = await connector.fetch_metadata("org_1")
        metadata_org2 = await connector.fetch_metadata("org_2")
        
        # Verify org isolation: each org has its own metadata
        assert metadata_org1['org_id'] == "org_1"
        assert metadata_org2['org_id'] == "org_2"
        
        # Verify org1 metadata contains only CustomObject1__c
        org1_object_names = [obj['name'] for obj in metadata_org1['objects']]
        assert 'CustomObject1__c' in org1_object_names
        assert 'CustomObject2__c' not in org1_object_names
        
        # Verify org2 metadata contains only CustomObject2__c
        org2_object_names = [obj['name'] for obj in metadata_org2['objects']]
        assert 'CustomObject2__c' in org2_object_names
        assert 'CustomObject1__c' not in org2_object_names
        
        # Verify org names are different
        assert metadata_org1['org_name'] == "Organization 1"
        assert metadata_org2['org_name'] == "Organization 2"
    
    @pytest.mark.asyncio
    async def test_org_isolation_cache_separation(self, connector, mock_salesforce, temp_cache_dir):
        """
        Test org isolation: cache files are separate for each org.
        
        **Validates: Requirement 1.5** - Org isolation
        """
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            # Connect two orgs
            await connector.connect_org(
                org_id="org_cache_1",
                username="user1@example.com",
                password="Password123",
                security_token="TOKEN1"
            )
            await connector.connect_org(
                org_id="org_cache_2",
                username="user2@example.com",
                password="Password456",
                security_token="TOKEN2"
            )
        
        # Fetch metadata for both orgs
        await connector.fetch_metadata("org_cache_1")
        await connector.fetch_metadata("org_cache_2")
        
        # Verify separate cache files exist
        cache_file_1 = temp_cache_dir / "org_cache_1.json"
        cache_file_2 = temp_cache_dir / "org_cache_2.json"
        
        assert cache_file_1.exists()
        assert cache_file_2.exists()
        
        # Verify cache files contain correct org_id
        with open(cache_file_1, 'r') as f:
            cache_data_1 = json.load(f)
            assert cache_data_1['org_id'] == "org_cache_1"
        
        with open(cache_file_2, 'r') as f:
            cache_data_2 = json.load(f)
            assert cache_data_2['org_id'] == "org_cache_2"
    
    @pytest.mark.asyncio
    async def test_org_isolation_connection_independence(self, connector, mock_salesforce):
        """
        Test org isolation: disconnecting one org doesn't affect others.
        
        **Validates: Requirement 1.5** - Org isolation
        """
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            # Connect three orgs
            await connector.connect_org(
                org_id="org_indep_1",
                username="user1@example.com",
                password="Password123",
                security_token="TOKEN1"
            )
            await connector.connect_org(
                org_id="org_indep_2",
                username="user2@example.com",
                password="Password456",
                security_token="TOKEN2"
            )
            await connector.connect_org(
                org_id="org_indep_3",
                username="user3@example.com",
                password="Password789",
                security_token="TOKEN3"
            )
        
        # Verify all three are connected
        assert connector.get_connection_count() == 3
        
        # Disconnect org_indep_2
        await connector.disconnect_org("org_indep_2")
        
        # Verify org_indep_1 and org_indep_3 are still connected
        assert connector.is_connected("org_indep_1")
        assert not connector.is_connected("org_indep_2")
        assert connector.is_connected("org_indep_3")
        assert connector.get_connection_count() == 2
        
        # Verify org_indep_1 and org_indep_3 can still fetch metadata
        metadata_1 = await connector.fetch_metadata("org_indep_1")
        metadata_3 = await connector.fetch_metadata("org_indep_3")
        
        assert metadata_1['org_id'] == "org_indep_1"
        assert metadata_3['org_id'] == "org_indep_3"
    
    @pytest.mark.asyncio
    async def test_credential_encryption_at_rest(self, connector, mock_salesforce, temp_credentials_file):
        """
        Test credential encryption: credentials are encrypted at rest.
        
        **Validates: Requirement 23.1** - Encrypt credentials at rest using AES-256
        """
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_encrypt",
                username="user@example.com",
                password="MySecretPassword123",
                security_token="MySecretToken456"
            )
        
        # Verify credentials file exists
        assert temp_credentials_file.exists()
        
        # Read raw file content
        with open(temp_credentials_file, 'rb') as f:
            raw_content = f.read()
        
        # Verify credentials are NOT in plain text
        assert b"MySecretPassword123" not in raw_content
        assert b"MySecretToken456" not in raw_content
        assert b"user@example.com" not in raw_content
        
        # Verify file is not empty (contains encrypted data)
        assert len(raw_content) > 0
    
    @pytest.mark.asyncio
    async def test_credential_decryption_for_reconnect(self, connector, mock_salesforce):
        """
        Test credential decryption: stored credentials can be decrypted for reconnect.
        
        **Validates: Requirement 23.1** - Credential encryption/decryption
        """
        original_password = "MySecretPassword123"
        original_token = "MySecretToken456"
        
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            # Initial connection
            await connector.connect_org(
                org_id="test_org_decrypt",
                username="user@example.com",
                password=original_password,
                security_token=original_token
            )
            
            # Manually remove from connection pool (simulate disconnection without deleting credentials)
            del connector._connections["test_org_decrypt"]
            del connector._org_info["test_org_decrypt"]
            
            # Reconnect using stored credentials
            result = await connector.reconnect_org("test_org_decrypt")
        
        # Verify reconnection succeeded (which means decryption worked)
        assert result is True
        assert connector.is_connected("test_org_decrypt")
    
    @pytest.mark.asyncio
    async def test_credential_encryption_multiple_orgs(self, connector, mock_salesforce, temp_credentials_file):
        """
        Test credential encryption: multiple org credentials are stored separately.
        
        **Validates: Requirement 23.1** - Credential encryption
        """
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            # Connect multiple orgs with different credentials
            await connector.connect_org(
                org_id="org_encrypt_1",
                username="user1@example.com",
                password="Password1",
                security_token="Token1"
            )
            await connector.connect_org(
                org_id="org_encrypt_2",
                username="user2@example.com",
                password="Password2",
                security_token="Token2"
            )
            await connector.connect_org(
                org_id="org_encrypt_3",
                username="user3@example.com",
                password="Password3",
                security_token="Token3"
            )
        
        # Verify all orgs have stored credentials
        stored_orgs = connector.auth_helper.list_stored_orgs()
        assert "org_encrypt_1" in stored_orgs
        assert "org_encrypt_2" in stored_orgs
        assert "org_encrypt_3" in stored_orgs
        
        # Verify credentials file contains encrypted data
        with open(temp_credentials_file, 'rb') as f:
            raw_content = f.read()
        
        # Verify none of the passwords are in plain text
        assert b"Password1" not in raw_content
        assert b"Password2" not in raw_content
        assert b"Password3" not in raw_content
        assert b"Token1" not in raw_content
        assert b"Token2" not in raw_content
        assert b"Token3" not in raw_content
    
    @pytest.mark.asyncio
    async def test_credential_deletion_on_disconnect(self, connector, mock_salesforce):
        """
        Test credential deletion: credentials are removed when org is disconnected.
        
        **Validates: Requirement 23.1** - Credential management
        """
        with patch('multi_agent_salesforce.multi_org.connector.Salesforce', return_value=mock_salesforce):
            await connector.connect_org(
                org_id="test_org_delete_creds",
                username="user@example.com",
                password="Password123",
                security_token="Token123"
            )
        
        # Verify credentials are stored
        stored_orgs = connector.auth_helper.list_stored_orgs()
        assert "test_org_delete_creds" in stored_orgs
        
        # Disconnect org
        await connector.disconnect_org("test_org_delete_creds")
        
        # Verify credentials are deleted
        stored_orgs_after = connector.auth_helper.list_stored_orgs()
        assert "test_org_delete_creds" not in stored_orgs_after
        
        # Verify reconnect fails due to missing credentials
        with pytest.raises(ConnectionError, match="No stored credentials"):
            await connector.reconnect_org("test_org_delete_creds")
