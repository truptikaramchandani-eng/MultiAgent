"""
Unit tests for MetadataCacheManager.

Tests cover:
- Cache creation and storage
- Cache retrieval and expiration
- Incremental refresh
- Org isolation validation
- Disk persistence
- Checksum computation

**Validates: Requirements 1.4, 1.5, 1.7**
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import shutil

from .metadata_cache import (
    MetadataCacheManager,
    MetadataCache,
    ObjectMetadata,
    OrgIsolationError
)


@pytest.fixture
def temp_cache_dir():
    """Create a temporary directory for cache files."""
    temp_dir = Path(tempfile.mkdtemp())
    yield temp_dir
    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def cache_manager(temp_cache_dir):
    """Create a MetadataCacheManager instance."""
    return MetadataCacheManager(cache_dir=temp_cache_dir, ttl_seconds=3600)


@pytest.fixture
def sample_object_metadata():
    """Create sample ObjectMetadata."""
    return ObjectMetadata(
        name="Account",
        label="Account",
        custom=False,
        queryable=True,
        createable=True,
        updateable=True,
        deletable=True,
        fields=[
            {'name': 'Id', 'label': 'Account ID', 'type': 'id'},
            {'name': 'Name', 'label': 'Account Name', 'type': 'string'}
        ],
        relationships=[
            {'name': 'Contacts', 'childObject': 'Contact', 'field': 'AccountId'}
        ],
        last_modified=datetime.now().isoformat(),
        checksum="abc123"
    )


@pytest.fixture
def sample_cache(sample_object_metadata):
    """Create sample MetadataCache."""
    now = datetime.now()
    return MetadataCache(
        org_id="test_org",
        org_name="Test Organization",
        fetched_at=now,
        expires_at=now + timedelta(hours=1),
        objects={'Account': sample_object_metadata},
        version="1.0"
    )


class TestObjectMetadata:
    """Tests for ObjectMetadata dataclass."""
    
    def test_to_dict(self, sample_object_metadata):
        """Test ObjectMetadata serialization."""
        data = sample_object_metadata.to_dict()
        assert data['name'] == 'Account'
        assert data['label'] == 'Account'
        assert len(data['fields']) == 2
        assert len(data['relationships']) == 1
    
    def test_from_dict(self, sample_object_metadata):
        """Test ObjectMetadata deserialization."""
        data = sample_object_metadata.to_dict()
        obj = ObjectMetadata.from_dict(data)
        assert obj.name == sample_object_metadata.name
        assert obj.label == sample_object_metadata.label
        assert len(obj.fields) == len(sample_object_metadata.fields)


class TestMetadataCache:
    """Tests for MetadataCache dataclass."""
    
    def test_to_dict(self, sample_cache):
        """Test MetadataCache serialization."""
        data = sample_cache.to_dict()
        assert data['org_id'] == 'test_org'
        assert data['org_name'] == 'Test Organization'
        assert 'Account' in data['objects']
        assert isinstance(data['fetched_at'], str)
    
    def test_from_dict(self, sample_cache):
        """Test MetadataCache deserialization."""
        data = sample_cache.to_dict()
        cache = MetadataCache.from_dict(data)
        assert cache.org_id == sample_cache.org_id
        assert cache.org_name == sample_cache.org_name
        assert 'Account' in cache.objects
    
    def test_is_expired_not_expired(self, sample_cache):
        """Test cache expiration check for non-expired cache."""
        assert not sample_cache.is_expired()
    
    def test_is_expired_expired(self):
        """Test cache expiration check for expired cache."""
        now = datetime.now()
        cache = MetadataCache(
            org_id="test_org",
            org_name="Test Org",
            fetched_at=now - timedelta(hours=2),
            expires_at=now - timedelta(hours=1),
            objects={},
            version="1.0"
        )
        assert cache.is_expired()
    
    def test_get_object_names(self, sample_cache):
        """Test getting object names from cache."""
        names = sample_cache.get_object_names()
        assert 'Account' in names
        assert len(names) == 1


class TestMetadataCacheManager:
    """Tests for MetadataCacheManager."""
    
    @pytest.mark.asyncio
    async def test_create_cache(self, cache_manager, sample_object_metadata):
        """Test creating a new cache."""
        cache = cache_manager.create_cache(
            org_id="test_org",
            org_name="Test Org",
            objects={'Account': sample_object_metadata}
        )
        assert cache.org_id == "test_org"
        assert cache.org_name == "Test Org"
        assert 'Account' in cache.objects
        assert not cache.is_expired()
    
    @pytest.mark.asyncio
    async def test_set_and_get_cache(self, cache_manager, sample_cache):
        """Test storing and retrieving cache."""
        # Store cache
        await cache_manager.set_cache(sample_cache)
        
        # Retrieve cache
        retrieved = await cache_manager.get_cache("test_org")
        assert retrieved is not None
        assert retrieved.org_id == "test_org"
        assert 'Account' in retrieved.objects
    
    @pytest.mark.asyncio
    async def test_get_cache_not_found(self, cache_manager):
        """Test retrieving non-existent cache."""
        cache = await cache_manager.get_cache("nonexistent_org")
        assert cache is None
    
    @pytest.mark.asyncio
    async def test_get_cache_expired(self, cache_manager):
        """Test retrieving expired cache returns None."""
        # Create expired cache
        now = datetime.now()
        expired_cache = MetadataCache(
            org_id="expired_org",
            org_name="Expired Org",
            fetched_at=now - timedelta(hours=2),
            expires_at=now - timedelta(hours=1),
            objects={},
            version="1.0"
        )
        
        # Store it
        await cache_manager.set_cache(expired_cache)
        
        # Try to retrieve - should return None because it's expired
        retrieved = await cache_manager.get_cache("expired_org")
        assert retrieved is None
    
    @pytest.mark.asyncio
    async def test_invalidate_cache(self, cache_manager, sample_cache):
        """Test cache invalidation."""
        # Store cache
        await cache_manager.set_cache(sample_cache)
        
        # Invalidate
        result = await cache_manager.invalidate_cache("test_org")
        assert result is True
        
        # Verify it's gone
        retrieved = await cache_manager.get_cache("test_org")
        assert retrieved is None
    
    @pytest.mark.asyncio
    async def test_invalidate_nonexistent_cache(self, cache_manager):
        """Test invalidating non-existent cache."""
        result = await cache_manager.invalidate_cache("nonexistent_org")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_disk_persistence(self, cache_manager, sample_cache, temp_cache_dir):
        """Test that cache is persisted to disk."""
        # Store cache
        await cache_manager.set_cache(sample_cache)
        
        # Check that file exists
        cache_file = temp_cache_dir / "test_org.json"
        assert cache_file.exists()
        
        # Verify file content
        with open(cache_file, 'r') as f:
            data = json.load(f)
        assert data['org_id'] == 'test_org'
    
    @pytest.mark.asyncio
    async def test_load_from_disk(self, cache_manager, sample_cache, temp_cache_dir):
        """Test loading cache from disk."""
        # Store cache
        await cache_manager.set_cache(sample_cache)
        
        # Clear memory cache
        cache_manager._memory_cache.clear()
        
        # Retrieve - should load from disk
        retrieved = await cache_manager.get_cache("test_org")
        assert retrieved is not None
        assert retrieved.org_id == "test_org"
    
    @pytest.mark.asyncio
    async def test_get_changed_objects_no_cache(self, cache_manager, sample_object_metadata):
        """Test getting changed objects when no cache exists."""
        current_objects = {'Account': sample_object_metadata}
        changed = await cache_manager.get_changed_objects("test_org", current_objects)
        
        # All objects are "changed" when no cache exists
        assert 'Account' in changed
    
    @pytest.mark.asyncio
    async def test_get_changed_objects_with_cache(self, cache_manager, sample_cache, sample_object_metadata):
        """Test getting changed objects with existing cache."""
        # Store cache
        await cache_manager.set_cache(sample_cache)
        
        # Create modified object with different checksum
        modified_obj = ObjectMetadata(
            name="Account",
            label="Account Modified",
            custom=False,
            queryable=True,
            createable=True,
            updateable=True,
            deletable=True,
            fields=[
                {'name': 'Id', 'label': 'Account ID', 'type': 'id'},
                {'name': 'Name', 'label': 'Account Name', 'type': 'string'},
                {'name': 'Phone', 'label': 'Phone', 'type': 'string'}  # New field
            ],
            relationships=[],
            last_modified=datetime.now().isoformat(),
            checksum="different_checksum"
        )
        
        current_objects = {'Account': modified_obj}
        changed = await cache_manager.get_changed_objects("test_org", current_objects)
        
        # Account should be detected as changed
        assert 'Account' in changed
    
    @pytest.mark.asyncio
    async def test_get_changed_objects_new_object(self, cache_manager, sample_cache):
        """Test detecting new objects."""
        # Store cache with Account
        await cache_manager.set_cache(sample_cache)
        
        # Add a new object
        new_obj = ObjectMetadata(
            name="Contact",
            label="Contact",
            custom=False,
            queryable=True,
            createable=True,
            updateable=True,
            deletable=True,
            fields=[],
            relationships=[],
            last_modified=datetime.now().isoformat(),
            checksum="contact_checksum"
        )
        
        current_objects = {
            'Account': sample_cache.objects['Account'],
            'Contact': new_obj
        }
        changed = await cache_manager.get_changed_objects("test_org", current_objects)
        
        # Only Contact should be detected as changed (new)
        assert 'Contact' in changed
        assert 'Account' not in changed
    
    @pytest.mark.asyncio
    async def test_update_cache_incrementally(self, cache_manager, sample_cache):
        """Test incremental cache update."""
        # Store initial cache
        await cache_manager.set_cache(sample_cache)
        
        # Create new object
        new_obj = ObjectMetadata(
            name="Contact",
            label="Contact",
            custom=False,
            queryable=True,
            createable=True,
            updateable=True,
            deletable=True,
            fields=[],
            relationships=[],
            last_modified=datetime.now().isoformat(),
            checksum="contact_checksum"
        )
        
        # Update incrementally
        await cache_manager.update_cache_incrementally("test_org", {'Contact': new_obj})
        
        # Retrieve and verify
        updated_cache = await cache_manager.get_cache("test_org")
        assert 'Account' in updated_cache.objects
        assert 'Contact' in updated_cache.objects
    
    @pytest.mark.asyncio
    async def test_org_isolation_validation(self, cache_manager, sample_cache):
        """Test org isolation validation."""
        # Valid cache should pass validation
        await cache_manager.set_cache(sample_cache)
        # No exception should be raised
    
    @pytest.mark.asyncio
    async def test_org_isolation_violation_missing_org_id(self, cache_manager):
        """Test org isolation validation fails for missing org_id."""
        # Create cache with empty org_id
        invalid_cache = MetadataCache(
            org_id="",
            org_name="Test Org",
            fetched_at=datetime.now(),
            expires_at=datetime.now() + timedelta(hours=1),
            objects={},
            version="1.0"
        )
        
        with pytest.raises(OrgIsolationError):
            await cache_manager.set_cache(invalid_cache)
    
    @pytest.mark.asyncio
    async def test_validate_org_isolation_all(self, cache_manager, sample_cache):
        """Test validating org isolation for all caches."""
        # Store valid cache
        await cache_manager.set_cache(sample_cache)
        
        # Validate all
        violations = await cache_manager.validate_org_isolation_all()
        assert len(violations) == 0
    
    @pytest.mark.asyncio
    async def test_compute_object_checksum(self, sample_object_metadata):
        """Test checksum computation."""
        checksum1 = MetadataCacheManager.compute_object_checksum(sample_object_metadata)
        checksum2 = MetadataCacheManager.compute_object_checksum(sample_object_metadata)
        
        # Same object should produce same checksum
        assert checksum1 == checksum2
        assert len(checksum1) == 64  # SHA256 hex digest length
    
    @pytest.mark.asyncio
    async def test_compute_object_checksum_different(self, sample_object_metadata):
        """Test checksum changes when object changes."""
        checksum1 = MetadataCacheManager.compute_object_checksum(sample_object_metadata)
        
        # Modify object
        sample_object_metadata.fields.append(
            {'name': 'Phone', 'label': 'Phone', 'type': 'string'}
        )
        checksum2 = MetadataCacheManager.compute_object_checksum(sample_object_metadata)
        
        # Checksums should be different
        assert checksum1 != checksum2
    
    @pytest.mark.asyncio
    async def test_get_cache_stats(self, cache_manager, sample_cache):
        """Test getting cache statistics."""
        # Store cache
        await cache_manager.set_cache(sample_cache)
        
        # Get stats
        stats = await cache_manager.get_cache_stats()
        assert stats['memory_cache_count'] == 1
        assert len(stats['orgs']) == 1
        assert stats['orgs'][0]['org_id'] == 'test_org'
        assert stats['orgs'][0]['object_count'] == 1
    
    @pytest.mark.asyncio
    async def test_cache_file_sanitization(self, cache_manager):
        """Test that org_id is sanitized for filename."""
        # Create cache with special characters in org_id
        cache = cache_manager.create_cache(
            org_id="test/org:123",
            org_name="Test Org",
            objects={}
        )
        
        await cache_manager.set_cache(cache)
        
        # Verify file was created with sanitized name
        cache_file = cache_manager._get_cache_file_path("test/org:123")
        assert cache_file.exists()
        assert "/" not in cache_file.name
        assert ":" not in cache_file.name
    
    @pytest.mark.asyncio
    async def test_corrupted_cache_file_handling(self, cache_manager, temp_cache_dir):
        """Test handling of corrupted cache files."""
        # Create corrupted cache file
        cache_file = temp_cache_dir / "corrupted_org.json"
        with open(cache_file, 'w') as f:
            f.write("invalid json {{{")
        
        # Try to load - should return None and delete corrupted file
        cache = await cache_manager.get_cache("corrupted_org")
        assert cache is None
        assert not cache_file.exists()
    
    @pytest.mark.asyncio
    async def test_org_id_mismatch_in_cache_file(self, cache_manager, sample_cache, temp_cache_dir):
        """Test handling of org_id mismatch in cache file."""
        # Store cache
        await cache_manager.set_cache(sample_cache)
        
        # Manually modify cache file to have different org_id
        cache_file = temp_cache_dir / "test_org.json"
        with open(cache_file, 'r') as f:
            data = json.load(f)
        data['org_id'] = 'different_org'
        with open(cache_file, 'w') as f:
            json.dump(data, f)
        
        # Clear memory cache
        cache_manager._memory_cache.clear()
        
        # Try to load - should detect mismatch and return None
        cache = await cache_manager.get_cache("test_org")
        assert cache is None
        assert not cache_file.exists()  # Should be deleted


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
