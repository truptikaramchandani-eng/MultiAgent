"""
Multi-Org Salesforce Connector for managing connections to multiple Salesforce organizations.

This module provides the MultiOrgConnector class that handles authentication,
connection pooling, metadata fetching, and org isolation for multiple Salesforce orgs.

**Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7**
"""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass, asdict
from simple_salesforce import Salesforce, SalesforceAuthenticationFailed
import aiofiles

from .auth_helper import (
    AuthHelper,
    sanitize_for_logging,
    validate_credentials,
    create_safe_error_message,
    CredentialValidationError,
    CredentialEncryptionError
)
from .metadata_cache import (
    MetadataCacheManager,
    MetadataCache,
    ObjectMetadata,
    OrgIsolationError
)


class ConnectionError(Exception):
    """Raised when connection to Salesforce org fails."""
    pass


class ConnectionPoolFullError(Exception):
    """Raised when connection pool has reached maximum capacity."""
    pass


@dataclass
class OrgInfo:
    """
    Data model for Salesforce organization information.
    
    **Validates: Requirement 1.3** - Tag all data with source org identifier
    """
    org_id: str
    org_name: str
    username: str
    connected_at: datetime
    last_sync: datetime
    metadata_cache: Dict
    instance_url: str
    
    def to_dict(self) -> Dict:
        """Convert OrgInfo to dictionary with serializable datetime."""
        data = asdict(self)
        data['connected_at'] = self.connected_at.isoformat()
        data['last_sync'] = self.last_sync.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'OrgInfo':
        """Create OrgInfo from dictionary with datetime parsing."""
        data['connected_at'] = datetime.fromisoformat(data['connected_at'])
        data['last_sync'] = datetime.fromisoformat(data['last_sync'])
        return cls(**data)


class MultiOrgConnector:
    """
    Manages connections to multiple Salesforce organizations.
    
    **Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7**
    
    Features:
    - Authenticate with username/password/security token
    - Maintain connection pool (up to 5 orgs)
    - Fetch and cache metadata per org (objects, fields, relationships)
    - Tag all data with source org identifier
    - Handle connection failures gracefully
    - Incremental metadata refresh
    - Org isolation validation
    """
    
    MAX_CONNECTIONS = 5  # Requirement 1.2: At least 5 orgs simultaneously
    METADATA_CACHE_TTL = 3600  # 1 hour in seconds
    
    def __init__(
        self,
        auth_helper: Optional[AuthHelper] = None,
        cache_dir: Optional[Path] = None,
        metadata_cache_manager: Optional[MetadataCacheManager] = None
    ):
        """
        Initialize MultiOrgConnector.
        
        Args:
            auth_helper: AuthHelper instance for credential management.
                        If None, creates a new instance.
            cache_dir: Directory for metadata cache. 
                      Defaults to multi_org/cache/
            metadata_cache_manager: MetadataCacheManager instance.
                                   If None, creates a new instance.
        """
        self.auth_helper = auth_helper or AuthHelper()
        
        if cache_dir is None:
            self.cache_dir = Path(__file__).parent / "cache"
        else:
            self.cache_dir = Path(cache_dir)
        
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Metadata cache manager
        self.metadata_cache_manager = metadata_cache_manager or MetadataCacheManager(
            cache_dir=self.cache_dir,
            ttl_seconds=self.METADATA_CACHE_TTL
        )
        
        # Connection pool: {org_id: Salesforce client}
        self._connections: Dict[str, Salesforce] = {}
        
        # Org information: {org_id: OrgInfo}
        self._org_info: Dict[str, OrgInfo] = {}
        
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()
    
    async def connect_org(
        self,
        org_id: str,
        username: str,
        password: str,
        security_token: str,
        domain: str = 'login'
    ) -> bool:
        """
        Authenticate and establish connection to a Salesforce organization.
        
        **Validates: Requirement 1.1** - Authenticate with username/password/security token
        **Validates: Requirement 1.2** - Maintain connections to at least 5 orgs
        **Validates: Requirement 1.6** - Return descriptive error on failure
        
        Args:
            org_id: Unique identifier for the organization
            username: Salesforce username (email format)
            password: Salesforce password
            security_token: Salesforce security token
            domain: Salesforce domain ('login' for production, 'test' for sandbox)
        
        Returns:
            True if connection successful
        
        Raises:
            ConnectionPoolFullError: If connection pool is full
            ConnectionError: If connection fails with descriptive message
            CredentialValidationError: If credentials are invalid
        """
        async with self._lock:
            # Check connection pool capacity
            if org_id not in self._connections and len(self._connections) >= self.MAX_CONNECTIONS:
                raise ConnectionPoolFullError(
                    f"Connection pool full. Maximum {self.MAX_CONNECTIONS} organizations allowed. "
                    f"Disconnect an org before connecting a new one."
                )
            
            # Validate credentials before attempting connection
            try:
                validate_credentials(username, password, security_token)
            except CredentialValidationError as e:
                raise ConnectionError(
                    f"Invalid credentials for org '{org_id}': {str(e)}"
                )
            
            try:
                # Attempt to connect to Salesforce
                sf = await asyncio.to_thread(
                    Salesforce,
                    username=username,
                    password=password,
                    security_token=security_token,
                    domain=domain
                )
                
                # Get org information
                org_info_response = await asyncio.to_thread(
                    sf.query,
                    "SELECT Id, Name FROM Organization LIMIT 1"
                )
                
                org_name = org_info_response['records'][0]['Name'] if org_info_response['records'] else org_id
                
                # Store connection
                self._connections[org_id] = sf
                
                # Create org info
                now = datetime.now()
                self._org_info[org_id] = OrgInfo(
                    org_id=org_id,
                    org_name=org_name,
                    username=username,
                    connected_at=now,
                    last_sync=now,
                    metadata_cache={},
                    instance_url=sf.sf_instance
                )
                
                # Encrypt and store credentials
                self.auth_helper.encrypt_credentials(org_id, username, password, security_token)
                
                return True
                
            except SalesforceAuthenticationFailed as e:
                # Requirement 1.6: Return descriptive error message
                safe_message = create_safe_error_message(e, org_id)
                raise ConnectionError(safe_message)
            
            except Exception as e:
                # Requirement 1.6: Return descriptive error message
                safe_message = create_safe_error_message(e, org_id)
                raise ConnectionError(safe_message)

    async def reconnect_org(self, org_id: str) -> bool:
        """
        Reconnect to a Salesforce organization using stored credentials.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            True if reconnection successful
            
        Raises:
            ConnectionError: If reconnection fails
        """
        try:
            # Load stored credentials
            credentials = self.auth_helper.decrypt_credentials(org_id)
            
            # Connect using decrypted credentials
            return await self.connect_org(
                org_id=org_id,
                username=credentials["username"],
                password=credentials["password"],
                security_token=credentials["security_token"]
            )
        except Exception as e:
            raise ConnectionError(f"Failed to reconnect org '{org_id}': {str(e)}")
    
    async def disconnect_org(self, org_id: str) -> bool:
        """
        Disconnect from a Salesforce organization and cleanup resources.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            True if disconnection successful, False if org not connected
        """
        async with self._lock:
            if org_id not in self._connections:
                return False
            
            # Remove connection
            del self._connections[org_id]
            
            # Remove org info
            if org_id in self._org_info:
                del self._org_info[org_id]
            
            # Delete stored credentials
            self.auth_helper.delete_credentials(org_id)
            
            # Delete cached metadata
            cache_file = self.cache_dir / f"{org_id}.json"
            if cache_file.exists():
                cache_file.unlink()
            
            return True
    
    async def test_connection(self, org_id: str) -> bool:
        """
        Test if connection to an organization is active and valid.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            True if connection is active and valid, False otherwise
        """
        if org_id not in self._connections:
            return False
        
        try:
            sf = self._connections[org_id]
            # Simple query to test connection
            await asyncio.to_thread(
                sf.query,
                "SELECT Id FROM Organization LIMIT 1"
            )
            return True
        except Exception:
            return False
    
    async def fetch_metadata(
        self,
        org_id: str,
        force_refresh: bool = False,
        incremental: bool = True,
        object_names: Optional[List[str]] = None
    ) -> Dict:
        """
        Fetch and cache metadata from a Salesforce organization.
        
        **Validates: Requirement 1.3** - Tag all data with source org identifier
        **Validates: Requirement 1.4** - Retrieve objects, fields, relationships
        **Validates: Requirement 1.5** - Org isolation validation
        **Validates: Requirement 1.7** - Cache metadata to reduce API calls
        
        Args:
            org_id: Unique identifier for the organization
            force_refresh: If True, bypass cache and fetch fresh metadata
            incremental: If True, only fetch changed objects (faster)
            object_names: Optional list of specific objects to fetch. If None, fetches all.
        
        Returns:
            Dictionary containing org metadata with org_id tag
        
        Raises:
            ConnectionError: If org is not connected
            OrgIsolationError: If org isolation validation fails
        """
        if org_id not in self._connections:
            raise ConnectionError(f"Organization '{org_id}' is not connected")
        
        # Check cache first (unless force refresh)
        if not force_refresh:
            cached_metadata = await self.metadata_cache_manager.get_cache(org_id)
            if cached_metadata:
                return self._cache_to_dict(cached_metadata)
        
        try:
            sf = self._connections[org_id]
            
            # Fetch global describe to get list of objects
            describe_result = await asyncio.to_thread(sf.describe)
            
            # Determine which objects to fetch detailed metadata for
            if object_names:
                # Fetch only specified objects
                objects_to_fetch = [
                    obj for obj in describe_result['sobjects']
                    if obj['name'] in object_names
                ]
            else:
                # Fetch all queryable objects
                objects_to_fetch = [
                    obj for obj in describe_result['sobjects']
                    if obj['queryable']
                ]
            
            # Fetch detailed metadata for each object
            detailed_objects = {}
            
            if incremental:
                # Get existing cache to determine what changed
                existing_cache = await self.metadata_cache_manager.get_cache(org_id)
                if existing_cache:
                    # Only fetch objects that might have changed
                    objects_to_fetch = await self._filter_changed_objects(
                        sf, objects_to_fetch, existing_cache
                    )
            
            # Fetch detailed metadata for selected objects
            for obj_info in objects_to_fetch:
                obj_name = obj_info['name']
                try:
                    obj_metadata = await self._fetch_object_metadata(sf, obj_name, obj_info)
                    detailed_objects[obj_name] = obj_metadata
                except Exception as e:
                    # Log error but continue with other objects
                    print(f"Warning: Failed to fetch metadata for {obj_name}: {str(e)}")
                    continue
            
            # Create or update cache
            if incremental and existing_cache:
                # Incremental update
                await self.metadata_cache_manager.update_cache_incrementally(
                    org_id, detailed_objects
                )
                # Get updated cache
                updated_cache = await self.metadata_cache_manager.get_cache(org_id)
                metadata_dict = self._cache_to_dict(updated_cache)
            else:
                # Full refresh
                cache = self.metadata_cache_manager.create_cache(
                    org_id=org_id,
                    org_name=self._org_info[org_id].org_name,
                    objects=detailed_objects
                )
                await self.metadata_cache_manager.set_cache(cache)
                metadata_dict = self._cache_to_dict(cache)
            
            # Update org info
            self._org_info[org_id].last_sync = datetime.now()
            self._org_info[org_id].metadata_cache = metadata_dict
            
            return metadata_dict
            
        except OrgIsolationError as e:
            # Re-raise org isolation errors
            raise
        except Exception as e:
            safe_message = create_safe_error_message(e, org_id)
            raise ConnectionError(f"Failed to fetch metadata: {safe_message}")
    
    async def _fetch_object_metadata(
        self,
        sf: Salesforce,
        obj_name: str,
        obj_info: Dict
    ) -> ObjectMetadata:
        """
        Fetch detailed metadata for a single Salesforce object.
        
        **Validates: Requirement 1.4** - Retrieve objects, fields, relationships
        
        Args:
            sf: Salesforce client
            obj_name: Name of the object
            obj_info: Basic object info from describe_global
        
        Returns:
            ObjectMetadata with fields and relationships
        """
        # Fetch detailed object description
        obj_describe = await asyncio.to_thread(
            getattr(sf, obj_name).describe
        )
        
        # Extract field information
        fields = []
        for field in obj_describe['fields']:
            fields.append({
                'name': field['name'],
                'label': field['label'],
                'type': field['type'],
                'length': field.get('length', 0),
                'required': not field['nillable'],
                'unique': field.get('unique', False),
                'custom': field.get('custom', False),
                'referenceTo': field.get('referenceTo', [])
            })
        
        # Extract relationship information
        relationships = []
        for rel in obj_describe.get('childRelationships', []):
            if rel.get('relationshipName'):
                relationships.append({
                    'name': rel['relationshipName'],
                    'childObject': rel['childSObject'],
                    'field': rel['field'],
                    'cascadeDelete': rel.get('cascadeDelete', False)
                })
        
        # Get last modified date (use current time as approximation)
        last_modified = datetime.now().isoformat()
        
        # Create ObjectMetadata
        obj_metadata = ObjectMetadata(
            name=obj_name,
            label=obj_info['label'],
            custom=obj_info['custom'],
            queryable=obj_info['queryable'],
            createable=obj_info['createable'],
            updateable=obj_info['updateable'],
            deletable=obj_info['deletable'],
            fields=fields,
            relationships=relationships,
            last_modified=last_modified,
            checksum=""  # Will be computed below
        )
        
        # Compute checksum for change detection
        obj_metadata.checksum = MetadataCacheManager.compute_object_checksum(obj_metadata)
        
        return obj_metadata
    
    async def _filter_changed_objects(
        self,
        sf: Salesforce,
        objects_to_check: List[Dict],
        existing_cache: MetadataCache
    ) -> List[Dict]:
        """
        Filter objects to only those that have changed since last cache.
        
        **Validates: Requirement 1.4** - Incremental refresh for changed objects
        
        Args:
            sf: Salesforce client
            objects_to_check: List of object info from describe_global
            existing_cache: Existing metadata cache
        
        Returns:
            List of objects that have changed or are new
        """
        changed_objects = []
        cached_names = existing_cache.get_object_names()
        
        for obj_info in objects_to_check:
            obj_name = obj_info['name']
            
            # New object
            if obj_name not in cached_names:
                changed_objects.append(obj_info)
                continue
            
            # For existing objects, we could check last modified date
            # For now, we'll use a simple heuristic: check if basic properties changed
            cached_obj = existing_cache.objects[obj_name]
            if (obj_info['label'] != cached_obj.label or
                obj_info['custom'] != cached_obj.custom):
                changed_objects.append(obj_info)
        
        return changed_objects
    
    def _cache_to_dict(self, cache: MetadataCache) -> Dict:
        """
        Convert MetadataCache to dictionary format.
        
        Args:
            cache: MetadataCache to convert
        
        Returns:
            Dictionary representation
        """
        return {
            'org_id': cache.org_id,
            'org_name': cache.org_name,
            'fetched_at': cache.fetched_at.isoformat(),
            'expires_at': cache.expires_at.isoformat(),
            'objects': [obj.to_dict() for obj in cache.objects.values()],
            'object_count': len(cache.objects)
        }
    
    def get_connected_orgs(self) -> List[OrgInfo]:
        """
        Get list of all connected organizations.
        
        Returns:
            List of OrgInfo objects for connected orgs
        """
        return list(self._org_info.values())
    
    def is_connected(self, org_id: str) -> bool:
        """
        Check if an organization is connected.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            True if org is connected, False otherwise
        """
        return org_id in self._connections
    
    def get_org_info(self, org_id: str) -> Optional[OrgInfo]:
        """
        Get information about a connected organization.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            OrgInfo object if org is connected, None otherwise
        """
        return self._org_info.get(org_id)
    
    def get_connection_count(self) -> int:
        """
        Get the number of currently connected organizations.
        
        Returns:
            Number of connected orgs
        """
        return len(self._connections)
    
    async def validate_org_isolation(self) -> bool:
        """
        Validate org isolation across all connected orgs.
        
        **Validates: Requirement 1.5** - Org isolation validation
        
        Returns:
            True if all orgs are properly isolated, False otherwise
        """
        violations = await self.metadata_cache_manager.validate_org_isolation_all()
        return len(violations) == 0
    
    async def get_cache_stats(self) -> Dict:
        """
        Get statistics about metadata cache.
        
        Returns:
            Dictionary with cache statistics
        """
        return await self.metadata_cache_manager.get_cache_stats()
    
    async def _load_metadata_cache(self, org_id: str) -> Optional[Dict]:
        """
        Load metadata from cache if available and not expired.
        
        DEPRECATED: Use metadata_cache_manager.get_cache() instead.
        Kept for backward compatibility.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            Cached metadata if valid, None otherwise
        """
        cache = await self.metadata_cache_manager.get_cache(org_id)
        if cache:
            return self._cache_to_dict(cache)
        return None
    
    async def _save_metadata_cache(self, org_id: str, metadata: Dict) -> None:
        """
        Save metadata to cache file.
        
        DEPRECATED: Use metadata_cache_manager.set_cache() instead.
        Kept for backward compatibility.
        
        Args:
            org_id: Unique identifier for the organization
            metadata: Metadata dictionary to cache
        """
        # This method is deprecated but kept for backward compatibility
        # The new fetch_metadata method uses metadata_cache_manager directly
        pass
    
    
    def get_salesforce_client(self, org_id: str) -> Optional[Salesforce]:
        """
        Get the Salesforce client for an organization.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            Salesforce client if org is connected, None otherwise
        """
        return self._connections.get(org_id)
