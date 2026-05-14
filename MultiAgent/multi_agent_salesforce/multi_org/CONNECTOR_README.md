# Multi-Org Salesforce Connector

## Overview

The Multi-Org Connector provides a robust solution for managing connections to multiple Salesforce organizations simultaneously. It handles authentication, connection pooling, metadata caching, and ensures complete data isolation between organizations.

## Features

- **Multi-Org Support**: Connect to up to 5 Salesforce organizations simultaneously
- **Secure Authentication**: Username/password/security token authentication with AES-256 encrypted credential storage
- **Connection Pool Management**: Automatic management of connection lifecycle
- **Metadata Caching**: Intelligent caching with 1-hour TTL to reduce API calls
- **Org Tagging**: All fetched data is tagged with source org identifier for complete isolation
- **Async Operations**: Non-blocking async/await API for high performance
- **Error Handling**: Descriptive error messages without exposing credentials
- **Connection Validation**: Test connection health at any time
- **Reconnection Support**: Reconnect to orgs using stored credentials

## Requirements

**Validates: Requirements 1.1, 1.2, 1.3, 1.6**

- Requirement 1.1: Authenticate with username/password/security token
- Requirement 1.2: Maintain connections to at least 5 orgs simultaneously
- Requirement 1.3: Tag all data with source org identifier
- Requirement 1.6: Return descriptive error messages on failure

## Installation

```bash
pip install simple-salesforce aiofiles cryptography
```

## Quick Start

```python
import asyncio
from multi_agent_salesforce.multi_org import MultiOrgConnector, ConnectionError

async def main():
    # Initialize connector
    connector = MultiOrgConnector()
    
    # Connect to a Salesforce org
    try:
        await connector.connect_org(
            org_id="my_org",
            username="user@example.com",
            password="YourPassword123",
            security_token="YourSecurityToken",
            domain="login"  # Use 'test' for sandbox
        )
        print("Connected successfully!")
    except ConnectionError as e:
        print(f"Connection failed: {e}")
    
    # Fetch metadata
    metadata = await connector.fetch_metadata("my_org")
    print(f"Org: {metadata['org_name']}")
    print(f"Objects: {metadata['object_count']}")
    
    # Disconnect
    await connector.disconnect_org("my_org")

asyncio.run(main())
```

## API Reference

### MultiOrgConnector

#### `__init__(auth_helper=None, cache_dir=None)`

Initialize the connector.

**Parameters:**
- `auth_helper` (AuthHelper, optional): Custom AuthHelper instance
- `cache_dir` (Path, optional): Directory for metadata cache

#### `async connect_org(org_id, username, password, security_token, domain='login')`

Connect to a Salesforce organization.

**Parameters:**
- `org_id` (str): Unique identifier for the organization
- `username` (str): Salesforce username (email format)
- `password` (str): Salesforce password
- `security_token` (str): Salesforce security token
- `domain` (str): 'login' for production, 'test' for sandbox

**Returns:** `bool` - True if connection successful

**Raises:**
- `ConnectionPoolFullError`: If connection pool is full (max 5 orgs)
- `ConnectionError`: If connection fails
- `CredentialValidationError`: If credentials are invalid

**Example:**
```python
await connector.connect_org(
    org_id="prod_org",
    username="admin@company.com",
    password="SecurePass123",
    security_token="ABC123TOKEN",
    domain="login"
)
```

#### `async disconnect_org(org_id)`

Disconnect from an organization and cleanup resources.

**Parameters:**
- `org_id` (str): Organization identifier

**Returns:** `bool` - True if disconnected, False if org not connected

**Example:**
```python
await connector.disconnect_org("prod_org")
```

#### `async test_connection(org_id)`

Test if connection to an organization is active and valid.

**Parameters:**
- `org_id` (str): Organization identifier

**Returns:** `bool` - True if connection is valid

**Example:**
```python
is_valid = await connector.test_connection("prod_org")
if not is_valid:
    await connector.reconnect_org("prod_org")
```

#### `async fetch_metadata(org_id, force_refresh=False)`

Fetch and cache metadata from a Salesforce organization.

**Parameters:**
- `org_id` (str): Organization identifier
- `force_refresh` (bool): Bypass cache and fetch fresh metadata

**Returns:** `dict` - Metadata dictionary with org_id tag

**Raises:**
- `ConnectionError`: If org is not connected

**Example:**
```python
metadata = await connector.fetch_metadata("prod_org")
print(f"Org ID: {metadata['org_id']}")  # Tagged with source org
print(f"Objects: {metadata['objects']}")
```

**Metadata Structure:**
```python
{
    'org_id': 'prod_org',  # Source org identifier tag
    'org_name': 'Production Org',
    'fetched_at': '2024-01-15T10:30:00',
    'objects': [
        {
            'name': 'Account',
            'label': 'Account',
            'custom': False,
            'queryable': True,
            'createable': True,
            'updateable': True,
            'deletable': True
        },
        # ... more objects
    ],
    'object_count': 150
}
```

#### `get_connected_orgs()`

Get list of all connected organizations.

**Returns:** `list[OrgInfo]` - List of OrgInfo objects

**Example:**
```python
orgs = connector.get_connected_orgs()
for org in orgs:
    print(f"{org.org_id}: {org.org_name}")
```

#### `is_connected(org_id)`

Check if an organization is connected.

**Parameters:**
- `org_id` (str): Organization identifier

**Returns:** `bool` - True if connected

#### `get_org_info(org_id)`

Get information about a connected organization.

**Parameters:**
- `org_id` (str): Organization identifier

**Returns:** `OrgInfo | None` - OrgInfo object or None

#### `get_connection_count()`

Get the number of currently connected organizations.

**Returns:** `int` - Number of connected orgs

#### `async reconnect_org(org_id)`

Reconnect to an organization using stored credentials.

**Parameters:**
- `org_id` (str): Organization identifier

**Returns:** `bool` - True if reconnection successful

**Raises:**
- `ConnectionError`: If reconnection fails or no stored credentials

**Example:**
```python
# Credentials are stored during initial connection
await connector.reconnect_org("prod_org")
```

#### `get_salesforce_client(org_id)`

Get the Salesforce client for direct API access.

**Parameters:**
- `org_id` (str): Organization identifier

**Returns:** `Salesforce | None` - Salesforce client or None

**Example:**
```python
sf = connector.get_salesforce_client("prod_org")
if sf:
    result = sf.query("SELECT Id, Name FROM Account LIMIT 10")
    print(result['records'])
```

### OrgInfo

Data model for organization information.

**Attributes:**
- `org_id` (str): Unique identifier
- `org_name` (str): Organization name
- `username` (str): Connected username
- `connected_at` (datetime): Connection timestamp
- `last_sync` (datetime): Last metadata sync timestamp
- `metadata_cache` (dict): Cached metadata
- `instance_url` (str): Salesforce instance URL

**Methods:**
- `to_dict()`: Convert to dictionary
- `from_dict(data)`: Create from dictionary

## Connection Pool Management

The connector enforces a maximum of 5 simultaneous connections (Requirement 1.2).

```python
# Connect 5 orgs (succeeds)
for i in range(5):
    await connector.connect_org(f"org_{i}", ...)

# Try to connect 6th org (fails)
try:
    await connector.connect_org("org_6", ...)
except ConnectionPoolFullError as e:
    print(f"Pool full: {e}")
    # Disconnect an org first
    await connector.disconnect_org("org_0")
    # Now you can connect the new org
    await connector.connect_org("org_6", ...)
```

## Metadata Caching

Metadata is automatically cached with a 1-hour TTL to reduce API calls.

```python
# First call - fetches from Salesforce
metadata1 = await connector.fetch_metadata("prod_org")

# Second call within 1 hour - uses cache (no API call)
metadata2 = await connector.fetch_metadata("prod_org")

# Force refresh - bypasses cache
metadata3 = await connector.fetch_metadata("prod_org", force_refresh=True)
```

Cache files are stored in `multi_org/cache/{org_id}.json`.

## Org Data Tagging

All fetched data is tagged with the source org identifier (Requirement 1.3).

```python
metadata = await connector.fetch_metadata("prod_org")
assert metadata['org_id'] == "prod_org"  # Always tagged

# This ensures complete data isolation between orgs
prod_metadata = await connector.fetch_metadata("prod_org")
sandbox_metadata = await connector.fetch_metadata("sandbox_org")

assert prod_metadata['org_id'] != sandbox_metadata['org_id']
```

## Error Handling

The connector provides descriptive error messages without exposing credentials (Requirement 1.6).

```python
try:
    await connector.connect_org(
        org_id="my_org",
        username="user@example.com",
        password="WrongPassword",
        security_token="WrongToken"
    )
except ConnectionError as e:
    # Error message is safe for logging
    print(f"Connection failed: {e}")
    # Output: "Authentication failed for org 'my_org'. Please verify your credentials."
    # Note: Password and token are NOT in the error message
```

## Security

### Credential Storage

Credentials are encrypted at rest using AES-256 encryption:

```python
# Credentials are automatically encrypted during connection
await connector.connect_org("my_org", username, password, token)

# Stored in encrypted format in multi_org/credentials.enc
# Can be decrypted only with the master key
```

### Master Key

Set the master key via environment variable:

```bash
export SALESFORCE_MASTER_KEY="your-secure-master-key"
```

If not set, a new key is generated (printed to console).

### Safe Logging

Use `sanitize_for_logging()` to remove credentials from logs:

```python
from multi_agent_salesforce.multi_org import sanitize_for_logging

data = {
    "org_id": "my_org",
    "username": "user@example.com",
    "password": "SecretPass123"
}

safe_data = sanitize_for_logging(data)
print(safe_data)
# Output: {'org_id': 'my_org', 'username': 'user@example.com', 'password': '***REDACTED***'}
```

## Testing

Run the test suite:

```bash
pytest multi_agent_salesforce/multi_org/test_connector.py -v
```

All 29 tests should pass, covering:
- Connection establishment
- Connection pool management
- Metadata fetching and caching
- Org tagging
- Error handling
- Credential security

## Examples

See `example_connector_usage.py` for a complete working example demonstrating all features.

## Architecture

```
MultiOrgConnector
├── AuthHelper (credential encryption)
├── Connection Pool (max 5 orgs)
├── Metadata Cache (1-hour TTL)
└── Salesforce Clients (simple-salesforce)
```

## Best Practices

1. **Always use try-except** when connecting to orgs
2. **Test connections** periodically with `test_connection()`
3. **Use reconnect_org()** for automatic credential retrieval
4. **Set master key** via environment variable in production
5. **Monitor connection count** to avoid pool limits
6. **Use force_refresh** sparingly to respect API limits
7. **Disconnect unused orgs** to free up pool slots

## Troubleshooting

### Connection Fails

```python
# Check credentials format
from multi_agent_salesforce.multi_org import validate_credentials

try:
    validate_credentials(username, password, security_token)
except CredentialValidationError as e:
    print(f"Invalid credentials: {e}")
```

### Pool Full

```python
# Check current connections
print(f"Connected: {connector.get_connection_count()}/5")

# Disconnect unused orgs
for org in connector.get_connected_orgs():
    if not await connector.test_connection(org.org_id):
        await connector.disconnect_org(org.org_id)
```

### Metadata Stale

```python
# Force refresh metadata
metadata = await connector.fetch_metadata("my_org", force_refresh=True)
```

## License

Part of the Multi-Agent Salesforce System.
