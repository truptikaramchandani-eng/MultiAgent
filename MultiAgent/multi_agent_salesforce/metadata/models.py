"""Data models for dynamic Salesforce metadata fetching."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class MetadataTypeInfo:
    """Information about a Salesforce metadata type."""
    
    name: str  # Official Salesforce type name (e.g., "ApexClass")
    xml_name: str  # XML name for Metadata API (e.g., "ApexClass")
    directory_name: str  # Directory name in package (e.g., "classes")
    suffix: str  # File suffix (e.g., "cls")
    in_folder: bool  # Whether type is stored in folders
    api_method: str  # "tooling" or "metadata"
    child_xml_names: Optional[List[str]] = None  # For types with children


@dataclass
class MetadataExtractionResult:
    """Result of LLM-based metadata type extraction from natural language query."""
    
    metadata_type: Optional[str]  # Extracted Salesforce metadata type name
    object_name: Optional[str]  # Optional object scope (e.g., "Account")
    confidence: float  # Confidence score 0.0-1.0
    raw_extraction: str  # Raw LLM output for debugging


@dataclass
class MetadataFetchResult:
    """Result of fetching metadata from Salesforce APIs."""
    
    metadata_type: str  # The metadata type that was fetched
    items: List[Dict[str, Any]]  # List of metadata items
    count: int  # Total number of items
    source: str  # "cache", "tooling_api", "metadata_api", "mock"
    fetch_time_ms: int  # Time taken to fetch in milliseconds
    error: Optional[str] = None  # Error message if fetch failed


@dataclass
class CacheEntry:
    """Cache entry for storing fetched metadata."""
    
    data: List[Dict[str, Any]]  # Cached metadata items
    timestamp: datetime  # When the data was cached
    org_id: str  # Organization ID
    metadata_type: str  # Type of metadata cached
    object_name: Optional[str] = None  # Object scope if applicable