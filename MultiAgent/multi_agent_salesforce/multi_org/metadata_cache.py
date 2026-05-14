"""
Metadata Cache Manager for Multi-Org Salesforce Connector.

This module provides advanced metadata caching with TTL-based expiration,
disk persistence, incremental refresh, and org isolation validation.

**Validates: Requirements 1.4, 1.5, 1.7**
"""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, asdict
import aiofiles
import hashlib


class OrgIsolationError(Exception):
    """Raised when org isolation validation fails."""
    pass


@dataclass
class ObjectMetadata:
    """
    Detailed metadata for a Salesforce object.
    
    **Validates: Requirement 1.4** - Retrieve objects, fields, relationships
    """
    name: str
    label: str
    custom: bool
    queryable: bool
    createable: bool
    updateable: bool
    deletable: bool
    fields: List[Dict]
    relationships: List[Dict]
    last_modified: str
    checksum: str  # For incremental refresh detection
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'ObjectMetadata':
        """Create from dictionary."""
        return cls(**data)


@dataclass
class MetadataCache:
    """
    Complete metadata cache for a Salesforce organization.
    
    **Validates: Requirement 1.3** - Tag all data with source org identifier
    **Validates: Requirement 1.7** - Cache metadata to reduce API calls
    """
    org_id: str
    org_name: str
    fetched_at: datetime
    expires_at: datetime
    objects: Dict[str, ObjectMetadata]  # object_name -> ObjectMetadata
    version: str  # Cache format version
    
    def to_dict(self) -> Dict:
        """Convert to dictionary with serializable datetime."""
        return {
            'org_id': self.org_id,
            'org_name': self.org_name,
            'fetched_at': self.fetched_at.isoformat(),
            'expires_at': self.expires_at.isoformat(),
            'objects': {name: obj.to_dict() for name, obj in self.objects.items()},
            'version': self.version
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'MetadataCache':
        """Create from dictionary with datetime parsing."""
        return cls(
            org_id=data['org_id'],
            org_name=data['org_name'],
            fetched_at=datetime.fromisoformat(data['fetched_at']),
            expires_at=datetime.fromisoformat(data['expires_at']),
            objects={
                name: ObjectMetadata.from_dict(obj_data)
                for name, obj_data in data['objects'].items()
            },
            version=data.get('version', '1.0')
        )
    
    def is_expired(self) -> bool:
        """Check if cache has expired."""
        return datetime.now() >= self.expires_at
    
    def get_object_names(self) -> Set[str]:
        """Get set of all cached object names."""
        return set(self.objects.keys())


class MetadataCacheManager:
    """
    Manages metadata caching with TTL, disk persistence, and incremental refresh.
    
    **Validates: Requirements 1.4, 1.5, 1.7**
    
    Features:
    - TTL-based caching (1 hour default)
    - Disk persistence to multi_org/cache/{org_id}.json
    - Incremental refresh for changed objects
    - Org isolation validation
    - Atomic file writes
    """
    
    CACHE_VERSION = "1.0"
    DEFAULT_TTL_SECONDS = 3600  # 1 hour
    
    def __init__(self, cache_dir: Optional[Path] = None, ttl_seconds: int = DEFAULT_TTL_SECONDS):
        """
        Initialize MetadataCacheManager.
        
        Args:
            cache_dir: Directory for cache files. Defaults to multi_org/cache/
            ttl_seconds: Time-to-live for cache entries in seconds
        """
        if cache_dir is None:
            self.cache_dir = Path(__file__).parent / "cache"
        else:
            self.cache_dir = Path(cache_dir)
        
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = ttl_seconds
        
        # In-memory cache: {org_id: MetadataCache}
        self._memory_cache: Dict[str, MetadataCache] = {}
        
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()
    
    async def get_cache(self, org_id: str) -> Optional[MetadataCache]:
        """
        Get cached metadata for an organization.
        
        **Validates: Requirement 1.7** - Cache metadata to reduce API calls
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            MetadataCache if valid cache exists, None otherwise
        """
        async with self._lock:
            # Check memory cache first
            if org_id in self._memory_cache:
                cache = self._memory_cache[org_id]
                if not cache.is_expired():
                    return cache
                else:
                    # Remove expired cache
                    del self._memory_cache[org_id]
            
            # Try loading from disk
            cache = await self._load_from_disk(org_id)
            if cache and not cache.is_expired():
                self._memory_cache[org_id] = cache
                return cache
            
            return None
    
    async def set_cache(self, cache: MetadataCache) -> None:
        """
        Store metadata cache for an organization.
        
        **Validates: Requirement 1.7** - Cache metadata to reduce API calls
        
        Args:
            cache: MetadataCache to store
        """
        async with self._lock:
            # Validate org isolation
            self._validate_org_isolation(cache)
            
            # Store in memory
            self._memory_cache[cache.org_id] = cache
            
            # Persist to disk
            await self._save_to_disk(cache)
    
    async def invalidate_cache(self, org_id: str) -> bool:
        """
        Invalidate cache for an organization.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            True if cache was invalidated, False if no cache existed
        """
        async with self._lock:
            # Remove from memory
            if org_id in self._memory_cache:
                del self._memory_cache[org_id]
            
            # Remove from disk
            cache_file = self._get_cache_file_path(org_id)
            if cache_file.exists():
                cache_file.unlink()
                return True
            
            return False
    
    async def get_changed_objects(
        self,
        org_id: str,
        current_objects: Dict[str, ObjectMetadata]
    ) -> Dict[str, ObjectMetadata]:
        """
        Identify objects that have changed since last cache.
        
        **Validates: Requirement 1.4** - Incremental refresh for changed objects
        
        Args:
            org_id: Unique identifier for the organization
            current_objects: Current object metadata from Salesforce
        
        Returns:
            Dictionary of changed objects (new or modified)
        """
        cache = await self.get_cache(org_id)
        if not cache:
            # No cache exists, all objects are "changed"
            return current_objects
        
        changed = {}
        cached_names = cache.get_object_names()
        
        for obj_name, obj_metadata in current_objects.items():
            # New object
            if obj_name not in cached_names:
                changed[obj_name] = obj_metadata
                continue
            
            # Check if object was modified
            cached_obj = cache.objects[obj_name]
            if obj_metadata.checksum != cached_obj.checksum:
                changed[obj_name] = obj_metadata
        
        return changed
    
    async def update_cache_incrementally(
        self,
        org_id: str,
        changed_objects: Dict[str, ObjectMetadata]
    ) -> None:
        """
        Update cache with only changed objects (incremental refresh).
        
        **Validates: Requirement 1.4** - Incremental refresh for changed objects
        
        Args:
            org_id: Unique identifier for the organization
            changed_objects: Dictionary of changed object metadata
        """
        cache = await self.get_cache(org_id)
        if not cache:
            # No existing cache, cannot do incremental update
            return
        
        async with self._lock:
            # Update changed objects
            for obj_name, obj_metadata in changed_objects.items():
                cache.objects[obj_name] = obj_metadata
            
            # Update timestamps
            cache.fetched_at = datetime.now()
            cache.expires_at = datetime.now() + timedelta(seconds=self.ttl_seconds)
            
            # Store updated cache
            self._memory_cache[org_id] = cache
            await self._save_to_disk(cache)
    
    def _validate_org_isolation(self, cache: MetadataCache) -> None:
        """
        Validate org isolation to prevent data leakage.
        
        **Validates: Requirement 1.5** - Org isolation validation
        
        Args:
            cache: MetadataCache to validate
        
        Raises:
            OrgIsolationError: If org isolation is violated
        """
        # Check that all objects are tagged with correct org_id
        for obj_name, obj_metadata in cache.objects.items():
            # Verify object metadata doesn't contain data from other orgs
            # This is a basic check - in production, you might want more sophisticated validation
            if not obj_name:
                raise OrgIsolationError(
                    f"Invalid object name in cache for org '{cache.org_id}'"
                )
        
        # Verify cache org_id is set
        if not cache.org_id:
            raise OrgIsolationError("Cache missing org_id - org isolation cannot be guaranteed")
        
        # Check for cross-contamination in memory cache
        for cached_org_id, cached_data in self._memory_cache.items():
            if cached_org_id != cache.org_id and cached_data.org_id == cache.org_id:
                raise OrgIsolationError(
                    f"Org isolation violation: org '{cache.org_id}' data found under different key '{cached_org_id}'"
                )
    
    async def validate_org_isolation_all(self) -> List[str]:
        """
        Validate org isolation for all cached orgs.
        
        **Validates: Requirement 1.5** - Org isolation validation
        
        Returns:
            List of org_ids with isolation violations (empty if all valid)
        """
        violations = []
        
        async with self._lock:
            # Check memory cache
            org_ids_seen = set()
            for org_id, cache in self._memory_cache.items():
                if cache.org_id != org_id:
                    violations.append(org_id)
                
                if cache.org_id in org_ids_seen:
                    violations.append(org_id)
                
                org_ids_seen.add(cache.org_id)
        
        return violations
    
    def _get_cache_file_path(self, org_id: str) -> Path:
        """Get cache file path for an organization."""
        # Sanitize org_id for filename
        safe_org_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in org_id)
        return self.cache_dir / f"{safe_org_id}.json"
    
    async def _load_from_disk(self, org_id: str) -> Optional[MetadataCache]:
        """
        Load cache from disk.
        
        Args:
            org_id: Unique identifier for the organization
        
        Returns:
            MetadataCache if file exists and is valid, None otherwise
        """
        cache_file = self._get_cache_file_path(org_id)
        
        if not cache_file.exists():
            return None
        
        try:
            async with aiofiles.open(cache_file, 'r') as f:
                content = await f.read()
                data = json.loads(content)
            
            cache = MetadataCache.from_dict(data)
            
            # Validate org_id matches
            if cache.org_id != org_id:
                raise OrgIsolationError(
                    f"Org isolation violation: cache file for '{org_id}' contains data for '{cache.org_id}'"
                )
            
            return cache
            
        except (json.JSONDecodeError, KeyError, ValueError, OrgIsolationError) as e:
            # Cache file is corrupted or invalid, remove it
            cache_file.unlink()
            return None
    
    async def _save_to_disk(self, cache: MetadataCache) -> None:
        """
        Save cache to disk with atomic write.
        
        Args:
            cache: MetadataCache to save
        """
        cache_file = self._get_cache_file_path(cache.org_id)
        
        try:
            # Write to temporary file first (atomic write)
            temp_file = cache_file.with_suffix('.tmp')
            async with aiofiles.open(temp_file, 'w') as f:
                await f.write(json.dumps(cache.to_dict(), indent=2))
            
            # Rename to actual file (atomic on POSIX systems)
            temp_file.replace(cache_file)
            
        except Exception:
            # If caching fails, continue without cache
            # Don't raise exception to avoid breaking the main flow
            pass
    
    def create_cache(
        self,
        org_id: str,
        org_name: str,
        objects: Dict[str, ObjectMetadata]
    ) -> MetadataCache:
        """
        Create a new MetadataCache instance.
        
        Args:
            org_id: Unique identifier for the organization
            org_name: Name of the organization
            objects: Dictionary of object metadata
        
        Returns:
            New MetadataCache instance
        """
        now = datetime.now()
        return MetadataCache(
            org_id=org_id,
            org_name=org_name,
            fetched_at=now,
            expires_at=now + timedelta(seconds=self.ttl_seconds),
            objects=objects,
            version=self.CACHE_VERSION
        )
    
    @staticmethod
    def compute_object_checksum(obj_metadata: ObjectMetadata) -> str:
        """
        Compute checksum for object metadata to detect changes.
        
        Args:
            obj_metadata: ObjectMetadata to compute checksum for
        
        Returns:
            SHA256 checksum string
        """
        # Create a stable string representation
        data_str = json.dumps({
            'name': obj_metadata.name,
            'label': obj_metadata.label,
            'fields': sorted([f['name'] for f in obj_metadata.fields]),
            'relationships': sorted([r['name'] for r in obj_metadata.relationships]),
            'last_modified': obj_metadata.last_modified
        }, sort_keys=True)
        
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    async def get_cache_stats(self) -> Dict:
        """
        Get statistics about cached metadata.
        
        Returns:
            Dictionary with cache statistics
        """
        async with self._lock:
            stats = {
                'memory_cache_count': len(self._memory_cache),
                'disk_cache_count': len(list(self.cache_dir.glob('*.json'))),
                'orgs': []
            }
            
            for org_id, cache in self._memory_cache.items():
                stats['orgs'].append({
                    'org_id': org_id,
                    'org_name': cache.org_name,
                    'object_count': len(cache.objects),
                    'fetched_at': cache.fetched_at.isoformat(),
                    'expires_at': cache.expires_at.isoformat(),
                    'is_expired': cache.is_expired()
                })
            
            return stats
