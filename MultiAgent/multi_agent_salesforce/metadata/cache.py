"""Metadata Cache for storing fetched Salesforce metadata."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from .models import CacheEntry

logger = logging.getLogger(__name__)


class MetadataCache:
    """Cache for storing fetched Salesforce metadata to avoid redundant API calls."""
    
    def __init__(self):
        """Initialize the metadata cache."""
        self.cache: Dict[str, CacheEntry] = {}
        logger.info("MetadataCache initialized")
    
    def get(self, key: str) -> Optional[List[Dict[str, Any]]]:
        """Get cached metadata.
        
        Args:
            key: Cache key in format {org_id}:{metadata_type}:{object_name or 'all'}
            
        Returns:
            Cached metadata items if found, None otherwise
        """
        entry = self.cache.get(key)
        if entry:
            cache_age_seconds = (datetime.now() - entry.timestamp).total_seconds()
            logger.debug(f"Cache hit for key '{key}' (age: {cache_age_seconds:.1f}s)")
            return entry.data
        
        logger.debug(f"Cache miss for key '{key}'")
        return None
    
    def set(self, key: str, data: List[Dict[str, Any]], org_id: str, metadata_type: str, object_name: Optional[str] = None) -> None:
        """Cache metadata.
        
        Args:
            key: Cache key in format {org_id}:{metadata_type}:{object_name or 'all'}
            data: Metadata items to cache
            org_id: Organization ID
            metadata_type: Type of metadata being cached
            object_name: Object scope if applicable
        """
        entry = CacheEntry(
            data=data,
            timestamp=datetime.now(),
            org_id=org_id,
            metadata_type=metadata_type,
            object_name=object_name
        )
        
        self.cache[key] = entry
        logger.debug(f"Cached {len(data)} items for key '{key}'")
    
    def clear(self) -> None:
        """Clear all cached metadata."""
        count = len(self.cache)
        self.cache.clear()
        logger.info(f"Cleared all cached metadata ({count} entries)")
    
    def clear_org(self, org_id: str) -> None:
        """Clear cache for specific org.
        
        Args:
            org_id: Organization ID to clear cache for
        """
        keys_to_remove = [key for key, entry in self.cache.items() if entry.org_id == org_id]
        
        for key in keys_to_remove:
            del self.cache[key]
        
        logger.info(f"Cleared cached metadata for org '{org_id}' ({len(keys_to_remove)} entries)")
    
    def generate_cache_key(self, org_id: str, metadata_type: str, object_name: Optional[str] = None) -> str:
        """Generate cache key.
        
        Args:
            org_id: Organization ID
            metadata_type: Type of metadata
            object_name: Object scope if applicable
            
        Returns:
            Cache key in format {org_id}:{metadata_type}:{object_name or 'all'}
        """
        object_scope = object_name if object_name else 'all'
        return f"{org_id}:{metadata_type}:{object_scope}"
    
    def __len__(self) -> int:
        """Return number of cached entries."""
        return len(self.cache)
    
    def __contains__(self, key: str) -> bool:
        """Check if a key is cached."""
        return key in self.cache