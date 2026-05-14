# Credential Validation Guide

## Overview

The Unified Intelligent Chat system now includes comprehensive credential validation to ensure data quality and provide clear feedback to users.

## Validation Rules

### Username Validation
- **Required Format**: Valid email address (e.g., `user@example.com`)
- **Pattern**: `username@domain.extension`
- **Examples**:
  - ✅ Valid: `demo@example.com`, `john.doe@company.com`, `admin@salesforce.com`
  - ❌ Invalid: `notanemail`, `user@`, `@domain.com`, `user domain.com`

### Password Validation
- **Minimum Length**: 8 characters
- **Examples**:
  - ✅ Valid: `password123`, `MySecurePass`, `Test1234`
  - ❌ Invalid: `short`, `pass`, `123`

### Security Token Validation
- **Mock Mode**: Optional (not used)
- **Live Mode**: Required for actual Salesforce connection

## Connection Modes

### Mock Mode (Default)
- **Purpose**: Testing and development without real Salesforce connection
- **Validation**: Checks credential format only
- **Behavior**:
  - Validates email format for username
  - Validates password length (minimum 8 characters)
  - Does NOT connect to real Salesforce
  - Returns simulated metadata for testing
- **Use When**:
  - Testing the interface
  - Developing new features
  - No Salesforce org available
  - Learning the system

### Live Mode
- **Purpose**: Connect to real Salesforce org
- **Validation**: Checks format AND attempts real connection
- **Requirements**:
  - Valid email format for username
  - Password (minimum 8 characters)
  - Security token (required)
- **Behavior**:
  - Validates all credential formats
  - Attempts actual Salesforce authentication
  - Fetches real metadata from your org
- **Use When**:
  - Working with real Salesforce data
  - Production use
  - Need actual org metadata

## Using the Test Connection Button

### Location
- Sidebar → ⚙️ Configuration → 🔌 Test Connection

### Steps
1. Select connection mode (Mock or Live)
2. Enter credentials:
   - Username (valid email)
   - Password (8+ characters)
   - Security Token (if using Live mode)
3. Click "🔌 Test Connection"
4. Review the result:
   - ✅ Success: Credentials are valid
   - ❌ Error: See error message for details

### Success Messages

**Mock Mode Success**:
```
✅ Mock mode: Credentials format validated (not verified against real Salesforce)
```

**Live Mode Success**:
```
✅ Live mode: Ready to connect to Salesforce
```

### Error Messages

**Invalid Email Format**:
```
❌ Invalid username format. Must be a valid email address (e.g., user@example.com)
```

**Short Password**:
```
❌ Invalid password. Must be at least 8 characters long
```

**Missing Security Token (Live Mode)**:
```
❌ Security token is required for live mode
```

## Visual Indicators

### Main Interface Badge
The main chat interface displays the current connection mode:

**Mock Mode**:
```
🧪 Mock Mode - Using simulated Salesforce data for testing
```

**Live Mode**:
```
🔴 Live Mode - Connected to real Salesforce
```

### Configuration Panel Warnings

**Mock Mode Info**:
```
🧪 Mock Mode: Credentials are validated for format only. 
No actual Salesforce connection is made. Use this for testing the interface.
```

**Live Mode Warning**:
```
🔴 Live Mode: Will connect to real Salesforce. Ensure credentials are correct.
```

## Testing the Validation

Run the validation test script:

```bash
cd MultiAgent/multi_agent_salesforce
python test_validation.py
```

This will test:
1. Invalid email format detection
2. Short password detection
3. Valid credentials in mock mode
4. Live mode without security token
5. Live mode with security token

## Common Issues and Solutions

### Issue: "Invalid username format"
**Solution**: Ensure username is a valid email address
- Must contain `@` symbol
- Must have domain extension (e.g., `.com`, `.org`)
- Example: `user@example.com`

### Issue: "Invalid password"
**Solution**: Use a password with at least 8 characters
- Minimum: 8 characters
- Can include letters, numbers, symbols
- Example: `password123`

### Issue: "Security token is required"
**Solution**: 
- Switch to Mock mode for testing, OR
- Obtain security token from Salesforce:
  1. Log into Salesforce
  2. Go to Settings → My Personal Information → Reset My Security Token
  3. Check your email for the new token
  4. Enter the token in the Security Token field

### Issue: Connection succeeds but no data
**Solution**: 
- In Mock mode: This is expected - mock data is returned
- In Live mode: Check Salesforce credentials and network connection

## Best Practices

1. **Start with Mock Mode**: Test the interface before connecting to real Salesforce
2. **Validate Credentials**: Always use the Test Connection button before starting work
3. **Use Strong Passwords**: Even in mock mode, use realistic passwords for testing
4. **Keep Security Tokens Secure**: Never share or commit security tokens to version control
5. **Switch Modes Carefully**: Be aware of which mode you're in to avoid confusion

## API Usage

For programmatic access:

```python
from shared_tools.tools_impl import validate_salesforce_connection

# Test credentials
result = validate_salesforce_connection(
    username="user@example.com",
    password="password123",
    security_token="abc123xyz",  # Optional for mock mode
    mode="mock"  # or "live"
)

if result["status"] == "success":
    print(f"✅ {result['message']}")
else:
    print(f"❌ {result['message']}")
```

## Changelog

### Version 1.1 (Current)
- Added email format validation for username
- Added minimum password length validation (8 characters)
- Added clear distinction between mock and live mode
- Added visual indicators for connection mode
- Added comprehensive error messages
- Added Test Connection button
- Added mode-specific warnings in UI

### Version 1.0 (Previous)
- Basic credential validation
- Mock mode accepted any non-empty credentials
- No format validation
