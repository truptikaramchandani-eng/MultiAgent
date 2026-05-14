"""Dynamic Salesforce Metadata Fetching Module.

This module provides dynamic fetching of ANY Salesforce metadata type through natural language queries.
It uses LLM-based extraction, dynamic type discovery via describeMetadata() API, and adaptive formatting.
"""

from .models import (
    MetadataTypeInfo,
    MetadataExtractionResult,
    MetadataFetchResult,
    CacheEntry
)
from .registry import MetadataTypeRegistry
from .cache import MetadataCache
from .matcher import FuzzyMetadataMatcher
from .extractor import LLMMetadataExtractor
from .fetcher import GenericMetadataFetcher
from .formatter import AdaptiveMetadataFormatter
from .errors import (
    MetadataError,
    MetadataTypeNotFoundError,
    AuthenticationError,
    RateLimitError,
    NoResultsFoundError,
    ObjectNotFoundError,
    TimeoutError,
    format_error_message,
    get_fuzzy_suggestions
)

__all__ = [
    "MetadataTypeInfo",
    "MetadataExtractionResult", 
    "MetadataFetchResult",
    "CacheEntry",
    "MetadataTypeRegistry",
    "MetadataCache",
    "FuzzyMetadataMatcher",
    "LLMMetadataExtractor",
    "GenericMetadataFetcher",
    "AdaptiveMetadataFormatter",
    "MetadataError",
    "MetadataTypeNotFoundError",
    "AuthenticationError",
    "RateLimitError",
    "NoResultsFoundError",
    "ObjectNotFoundError",
    "TimeoutError",
    "format_error_message",
    "get_fuzzy_suggestions"
]