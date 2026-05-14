# Multi-Org Credential Encryption Module

This module provides secure credential storage and management for multiple Salesforce organizations using AES-256 encryption.

## Features

- **AES-256 Encryption**: Industry-standard encryption for credentials at rest
- **Multi-Org Support**: Store and manage credentials for multiple Salesforce organizations
- **Credential Validation**: Validate credential format before storage
- **Logging Safety**: Sanitize sensitive data to prevent credential exposure in logs
- **Safe Error Messages**: Generate user-friendly error messages without exposing credentials
- **Atomic File Operations**: Prevent data corruption during credential storage

## Requirements

**Validates:**
- Requirement 23.1: Encrypt Salesforce credentials at rest using AES-256 encryption
- Requirement 23.2: Do not log passwords or security tokens in plain text
- Requirement 1.6: Return descriptive error messages without exposing credentials

## Installation

The required dependencies are already included in `requirements.txt`:

```
cryptography
```

## Quick Start

### 1. Set Master Encryption Key

Set the `SALESFORCE_MASTER_KEY` environment variable:

```bash
# Linux/Mac
export SALESFORCE_MASTER_KEY="your-secure-master-key-here"

# Windows
set SALESFORCE_MASTER_KEY=your-secure-master-key-here
```

If not set, a new key will be generated automatically (not recommended for production).

### 2. Basic Usage

```python
from multi_agent_salesforce.multi_org.auth_helper import AuthHelper

# Initialize
auth_helper = AuthHelper()

# Store credentials
auth_helper.encrypt_credentials(
    org_id="production_org",
    username="admin@company.com",
    password="SecurePassword123!",
    security_token="ABC123TOKEN"
)

# Retrieve credentials
credentials = auth_helper.decrypt_credentials("production_org")
print(credentials["username"])  # admin@company.com
```

## API Reference

### AuthHelper Class

Main class for credential encryption and management.

#### `__init__(credentials_file=None, master_key=None)`

Initialize AuthHelper.

**Parameters:**
- `credentials_file` (Path, optional): Path to encrypted credentials file. Defaults to `multi_org/credentials.enc`
- `master_key` (str, optional): Master encryption key. If not provided, uses `SALESFORCE_MASTER_KEY` environment variable

#### `encrypt_credentials(org_id, username, password, security_token)`

Encrypt and store Salesforce credentials.

**Parameters:**
- `org_id` (str): Unique identifier for the Salesforce organization
- `username` (str): Salesforce username
- `password` (str): Salesforce password
- `security_token` (str): Salesforce security token

**Raises:**
- `CredentialEncryptionError`: If encryption fails

#### `decrypt_credentials(org_id)`

Decrypt and retrieve Salesforce credentials.

**Parameters:**
- `org_id` (str): Unique identifier for the Salesforce organization

**Returns:**
- `dict`: Dictionary with keys: `username`, `password`, `security_token`

**Raises:**
- `CredentialEncryptionError`: If decryption fails or org not found

#### `delete_credentials(org_id)`

Delete stored credentials for an organization.

**Parameters:**
- `org_id` (str): Unique identifier for the Salesforce organization

**Returns:**
- `bool`: True if credentials were deleted, False if org not found

#### `list_stored_orgs()`

List all organization IDs with stored credentials.

**Returns:**
- `list[str]`: List of org IDs

### Utility Functions

#### `validate_credentials(username, password, security_token)`

Validate credential format before storage or use.

**Parameters:**
- `username` (str): Salesforce username (email format)
- `password` (str): Salesforce password (minimum 8 characters)
- `security_token` (str): Salesforce security token

**Raises:**
- `CredentialValidationError`: If credentials are invalid

**Example:**
```python
from multi_agent_salesforce.multi_org.auth_helper import validate_credentials

try:
    validate_credentials("user@example.com", "password123", "TOKEN")
except CredentialValidationError as e:
    print(f"Invalid credentials: {e}")
```

#### `sanitize_for_logging(data, sensitive_keys=None)`

Sanitize sensitive data for logging by masking passwords and tokens.

**Parameters:**
- `data` (dict): Dictionary containing potentially sensitive data
- `sensitive_keys` (list[str], optional): List of keys to mask. Defaults to common credential keys.

**Returns:**
- `dict`: Dictionary with sensitive values masked as `***REDACTED***`

**Example:**
```python
from multi_agent_salesforce.multi_org.auth_helper import sanitize_for_logging

data = {
    "username": "user@example.com",
    "password": "secret123",
    "org_id": "org_001"
}

safe_data = sanitize_for_logging(data)
print(safe_data)
# Output: {"username": "user@example.com", "password": "***REDACTED***", "org_id": "org_001"}
```

#### `create_safe_error_message(error, org_id)`

Create a user-friendly error message without exposing credentials.

**Parameters:**
- `error` (Exception): The original exception
- `org_id` (str): Organization identifier

**Returns:**
- `str`: Safe error message for user display

**Example:**
```python
from multi_agent_salesforce.multi_org.auth_helper import create_safe_error_message

try:
    # Some operation that fails
    raise Exception("Authentication failed: invalid password")
except Exception as e:
    safe_message = create_safe_error_message(e, "prod_org")
    print(safe_message)
    # Output: "Authentication failed for org 'prod_org'. Please verify your credentials."
```

## Security Best Practices

### 1. Master Key Management

- **Never hardcode** the master key in your code
- Use environment variables or secure key management systems
- Rotate master keys periodically
- Use different keys for different environments (dev, staging, production)

### 2. Credential Storage

- The encrypted credentials file (`credentials.enc`) is stored in the `multi_org/` directory
- Ensure this file has appropriate file permissions (read/write for application only)
- Include `credentials.enc` in `.gitignore` to prevent committing to version control
- Backup encrypted credentials securely

### 3. Logging

Always use `sanitize_for_logging()` before logging any data that might contain credentials:

```python
import logging
from multi_agent_salesforce.multi_org.auth_helper import sanitize_for_logging

# Bad - exposes credentials
logging.info(f"Connecting with: {connection_data}")

# Good - sanitizes credentials
logging.info(f"Connecting with: {sanitize_for_logging(connection_data)}")
```

### 4. Error Handling

Always use `create_safe_error_message()` when displaying errors to users:

```python
from multi_agent_salesforce.multi_org.auth_helper import create_safe_error_message

try:
    # Connect to Salesforce
    pass
except Exception as e:
    # Bad - might expose credentials in error message
    print(f"Error: {e}")
    
    # Good - creates safe error message
    safe_message = create_safe_error_message(e, org_id)
    print(safe_message)
```

## Encryption Details

### Algorithm

- **Encryption**: AES-256-CBC (Advanced Encryption Standard with 256-bit key in Cipher Block Chaining mode)
- **Key Derivation**: PBKDF2-HMAC-SHA256 with 100,000 iterations
- **Initialization Vector (IV)**: Random 16-byte IV generated for each encryption operation
- **Padding**: PKCS7 padding to align data to 128-bit block size

### Storage Format

Encrypted credentials are stored in JSON format:

```json
{
  "org_id_1": "base64_encoded_encrypted_data_with_iv",
  "org_id_2": "base64_encoded_encrypted_data_with_iv"
}
```

Each encrypted value contains:
1. First 16 bytes: Random IV
2. Remaining bytes: AES-256-CBC encrypted credential data

## Testing

Run the test suite:

```bash
# Run all tests
pytest multi_agent_salesforce/multi_org/test_auth_helper.py -v

# Run specific test class
pytest multi_agent_salesforce/multi_org/test_auth_helper.py::TestAuthHelper -v

# Run with coverage
pytest multi_agent_salesforce/multi_org/test_auth_helper.py --cov=multi_agent_salesforce.multi_org.auth_helper
```

## Examples

See `example_usage.py` for comprehensive examples:

```bash
cd multi_agent_salesforce/multi_org
python example_usage.py
```

## Troubleshooting

### Issue: "No master key found" warning

**Solution:** Set the `SALESFORCE_MASTER_KEY` environment variable before running the application.

### Issue: "Failed to decrypt credentials"

**Possible causes:**
- Master key changed since credentials were encrypted
- Credentials file corrupted
- Wrong org_id specified

**Solution:** Re-encrypt credentials with the current master key.

### Issue: "Credential validation failed"

**Solution:** Ensure credentials meet the validation requirements:
- Username must be a valid email address
- Password must be at least 8 characters
- Security token must not be empty

## File Structure

```
multi_org/
├── __init__.py
├── auth_helper.py          # Main encryption module
├── test_auth_helper.py     # Unit tests
├── example_usage.py        # Usage examples
├── README.md               # This file
├── credentials.enc         # Encrypted credentials (created at runtime)
└── cache/                  # Metadata cache directory
```

## Org Registry

The Multi-Org Connector includes a built-in org registry for managing multiple Salesforce organization connections.

### OrgInfo Dataclass

Stores metadata for each connected organization:

```python
@dataclass
class OrgInfo:
    org_id: str              # Unique identifier
    org_name: str            # Organization name from Salesforce
    username: str            # Connected username
    connected_at: datetime   # Connection timestamp
    last_sync: datetime      # Last metadata sync timestamp
    metadata_cache: Dict     # Cached metadata
    instance_url: str        # Salesforce instance URL
```

### Org Registry Methods

```python
from multi_agent_salesforce.multi_org.connector import MultiOrgConnector

connector = MultiOrgConnector()

# Get all connected orgs
connected_orgs = connector.get_connected_orgs()
for org in connected_orgs:
    print(f"{org.org_name}: {org.username}")

# Get specific org info
org_info = connector.get_org_info("prod_org")
if org_info:
    print(f"Connected at: {org_info.connected_at}")

# Check connection status
if connector.is_connected("prod_org"):
    print("Production org is connected")

# Get connection count
count = connector.get_connection_count()
print(f"Connected to {count} org(s)")
```

### Org Registry Examples

See `example_org_registry.py` for comprehensive examples:

```bash
cd multi_agent_salesforce/multi_org
python -m multi_agent_salesforce.multi_org.example_org_registry
```

**Validates:**
- Requirement 1.2: Maintain connections to at least 5 Salesforce orgs simultaneously
- Requirement 1.3: Tag all data with source org identifier

## License

This module is part of the Multi-Org RAG Parallel Multi-Agent System.
