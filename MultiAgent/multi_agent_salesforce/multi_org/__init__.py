"""Multi-organization Salesforce connector module."""

from .auth_helper import (
    AuthHelper,
    CredentialEncryptionError,
    CredentialValidationError,
    sanitize_for_logging,
    validate_credentials,
    create_safe_error_message,
)

from .connector import (
    MultiOrgConnector,
    OrgInfo,
    ConnectionError,
    ConnectionPoolFullError,
)

from .metadata_cache import (
    MetadataCacheManager,
    MetadataCache,
    ObjectMetadata,
    OrgIsolationError,
)

__all__ = [
    "AuthHelper",
    "CredentialEncryptionError",
    "CredentialValidationError",
    "sanitize_for_logging",
    "validate_credentials",
    "create_safe_error_message",
    "MultiOrgConnector",
    "OrgInfo",
    "ConnectionError",
    "ConnectionPoolFullError",
    "MetadataCacheManager",
    "MetadataCache",
    "ObjectMetadata",
    "OrgIsolationError",
]

