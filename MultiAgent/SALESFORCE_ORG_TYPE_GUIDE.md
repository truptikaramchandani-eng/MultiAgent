# Salesforce Org Type Selection Guide

## Overview

The system now supports connecting to both **Production** and **Sandbox** Salesforce orgs with automatic routing to the appropriate login endpoint.

## Org Types

### Production Org
- **Login URL**: `login.salesforce.com`
- **Use For**: Production environments, live data
- **Typical Users**: End users, production admins
- **Data**: Real business data

### Sandbox Org
- **Login URL**: `test.salesforce.com`
- **Use For**: Development, testing, training
- **Typical Users**: Developers, testers, trainers
- **Data**: Copy of production data or test data

## How to Use

### 1. Select Connection Mode

**Mock Mode** (Default):
- Simulates Salesforce connection
- No real authentication
- Returns sample metadata
- Use for: Testing the interface

**Live Mode**:
- Connects to real Salesforce
- Requires valid credentials
- Fetches actual org metadata
- Use for: Real work with Salesforce data

### 2. Select Org Type

**Production**:
- Connects to `login.salesforce.com`
- For production orgs

**Sandbox**:
- Connects to `test.salesforce.com`
- For sandbox orgs

### 3. Enter Credentials

**Username**: Your Salesforce email (e.g., `user@company.com`)
**Password**: Your Salesforce password (8+ characters)
**Security Token**: Required for Live mode only

### 4. Test Connection

Click "🔌 Test Connection" to verify:
- Credential format (Mock mode)
- Actual connection (Live mode)
- Org information (Live mode)

## Connection Examples

### Example 1: Mock Production Org

```
Connection Mode: mock
Org Type: production
Username: demo@example.com
Password: password123
Security Token: (not required)
```

**Result**: 
```
✅ Mock mode: Credentials format validated (simulating production org)
```

### Example 2: Mock Sandbox Org

```
Connection Mode: mock
Org Type: sandbox
Username: demo@example.com
Password: password123
Security Token: (not required)
```

**Result**:
```
✅ Mock mode: Credentials format validated (simulating sandbox org)
```

### Example 3: Live Production Org

```
Connection Mode: live
Org Type: production
Username: your.email@company.com
Password: YourPassword123
Security Token: abc123xyz456
```

**Result** (if successful):
```
✅ Connected to Production org: Your Company Name
```

### Example 4: Live Sandbox Org

```
Connection Mode: live
Org Type: sandbox
Username: your.email@company.com.sandbox
Password: YourPassword123
Security Token: abc123xyz456
```

**Result** (if successful):
```
✅ Connected to Sandbox org: Your Company Name - Sandbox
```

## Understanding Salesforce Login URLs

### Production Login
- **URL**: https://login.salesforce.com
- **For**: All production orgs
- **Username**: Usually `user@company.com`

### Sandbox Login
- **URL**: https://test.salesforce.com
- **For**: All sandbox orgs
- **Username**: Usually `user@company.com.sandboxname`
  - Example: `admin@acme.com.dev` for a sandbox named "dev"

## Getting Your Security Token

### For Production Org:
1. Log into https://login.salesforce.com
2. Click your profile icon → Settings
3. My Personal Information → Reset My Security Token
4. Check your email for the new token

### For Sandbox Org:
1. Log into https://test.salesforce.com
2. Click your profile icon → Settings
3. My Personal Information → Reset My Security Token
4. Check your email for the new token

## Error Messages

### "Invalid username, password, or security token"
- **Cause**: Credentials are incorrect
- **Solution**: 
  - Verify username (check for `.sandboxname` suffix for sandboxes)
  - Verify password
  - Reset security token if needed
  - Ensure you selected the correct org type

### "simple-salesforce library not installed"
- **Cause**: Required Python library missing
- **Solution**: Run `pip install simple-salesforce`

### "SSL certificate error"
- **Cause**: Network or SSL configuration issue
- **Solution**: Check your network connection and firewall settings

### "Connection timeout"
- **Cause**: Network connectivity issue
- **Solution**: Check your internet connection

## Visual Indicators

### Main Interface Badge

**Mock Mode - Production**:
```
🧪 Mock Mode - Using simulated Salesforce data for testing (Production)
```

**Mock Mode - Sandbox**:
```
🧪 Mock Mode - Using simulated Salesforce data for testing (Sandbox)
```

**Live Mode - Production**:
```
🔴 Live Mode - Connected to Production org
```

**Live Mode - Sandbox**:
```
🔴 Live Mode - Connected to Sandbox org
```

### Configuration Panel Warnings

**Mock Mode**:
```
🧪 Mock Mode: Simulating production org. Credentials are validated for format only. 
No actual Salesforce connection is made.
```

**Live Mode - Production**:
```
🔴 Live Mode: Will connect to production org at login.salesforce.com. 
Ensure credentials are correct.
```

**Live Mode - Sandbox**:
```
🔴 Live Mode: Will connect to sandbox org at test.salesforce.com. 
Ensure credentials are correct.
```

## Workflow

### Development Workflow (Recommended)

1. **Start with Mock Mode**:
   - Test the interface
   - Verify credential format
   - Explore features

2. **Connect to Sandbox**:
   - Switch to Live mode
   - Select Sandbox org type
   - Enter sandbox credentials
   - Test with real sandbox data

3. **Connect to Production** (when ready):
   - Switch to Production org type
   - Enter production credentials
   - Work with live data

### Quick Testing Workflow

1. **Mock Mode**: Test interface quickly
2. **Live Sandbox**: Verify with real data
3. **Live Production**: Deploy to production

## Metadata Fetching

When connected in Live mode, the system will:

1. **Authenticate** with the selected org type
2. **Verify Connection** by querying org information
3. **Fetch Metadata** for standard objects:
   - Account
   - Contact
   - Opportunity
   - Case
   - Lead
4. **Display Results** in the chat interface

## Security Best Practices

1. **Never share security tokens**: Keep them confidential
2. **Use Sandbox first**: Test with sandbox before production
3. **Rotate tokens regularly**: Reset security tokens periodically
4. **Use strong passwords**: Minimum 8 characters, complex passwords
5. **Monitor access**: Review login history in Salesforce

## Troubleshooting

### Issue: "Connected but unable to retrieve org information"
**Solution**: Check user permissions - ensure API access is enabled

### Issue: Wrong org type selected
**Symptoms**: Connection fails even with correct credentials
**Solution**: 
- Production credentials → Select "production"
- Sandbox credentials → Select "sandbox"

### Issue: Sandbox username format
**Common Mistake**: Using production username for sandbox
**Solution**: Append sandbox name to username
- Production: `user@company.com`
- Sandbox: `user@company.com.sandboxname`

## Technical Details

### Authentication Flow

1. **Validate Format**: Check email format and password length
2. **Determine Domain**: 
   - Production → `None` (uses default `login.salesforce.com`)
   - Sandbox → `"test"` (uses `test.salesforce.com`)
3. **Authenticate**: Connect using `simple-salesforce` library
4. **Verify**: Query Organization object to confirm connection
5. **Return**: Success message with org name and type

### API Endpoints

**Production**:
```python
Salesforce(
    username=username,
    password=password,
    security_token=security_token,
    domain=None  # Uses login.salesforce.com
)
```

**Sandbox**:
```python
Salesforce(
    username=username,
    password=password,
    security_token=security_token,
    domain="test"  # Uses test.salesforce.com
)
```

## Summary

| Feature | Production | Sandbox |
|---------|-----------|---------|
| Login URL | login.salesforce.com | test.salesforce.com |
| Username Format | user@company.com | user@company.com.sandbox |
| Security Token | Required (Live) | Required (Live) |
| Data Type | Live data | Test/Copy data |
| Use Case | Production work | Development/Testing |

## Next Steps

1. **Install Dependencies** (for Live mode):
   ```bash
   pip install simple-salesforce
   ```

2. **Get Credentials**:
   - Username from your Salesforce admin
   - Password (your Salesforce password)
   - Security token (reset from Salesforce settings)

3. **Test Connection**:
   - Start with Mock mode
   - Move to Sandbox (if available)
   - Finally connect to Production

4. **Start Using**:
   - Ask questions about your org
   - Fetch metadata
   - Analyze requirements
   - Query knowledge base
