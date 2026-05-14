# Test Invalid Credentials - Step by Step

## Understanding the Validation

The system validates **FORMAT**, not whether the credentials exist in a real Salesforce org.

### ✅ Valid Format (Will Pass in Mock Mode)
- `demo@example.com` + `password123` → **VALID** (correct email format, 8+ chars)
- `test@company.com` + `mypassword` → **VALID** (correct email format, 8+ chars)
- `user.name@domain.org` + `12345678` → **VALID** (correct email format, 8+ chars)

### ❌ Invalid Format (Will Fail)
- `randomtext` + `password123` → **INVALID** (not an email)
- `user@` + `password123` → **INVALID** (incomplete email)
- `demo@example.com` + `short` → **INVALID** (password too short)

## Step-by-Step Tests

### Test 1: Invalid Username (No @ Symbol)

1. Open http://localhost:8505
2. Click sidebar → ⚙️ Configuration
3. Enter:
   ```
   Username: randomtext
   Password: password123
   Mode: mock
   ```
4. Click "🔌 Test Connection"
5. **Expected Result**: 
   ```
   ❌ Invalid username format. Must be a valid email address (e.g., user@example.com)
   ```

### Test 2: Invalid Username (Incomplete Email)

1. Enter:
   ```
   Username: user@
   Password: password123
   Mode: mock
   ```
2. Click "🔌 Test Connection"
3. **Expected Result**: 
   ```
   ❌ Invalid username format. Must be a valid email address (e.g., user@example.com)
   ```

### Test 3: Invalid Username (Missing Domain)

1. Enter:
   ```
   Username: @domain.com
   Password: password123
   Mode: mock
   ```
2. Click "🔌 Test Connection"
3. **Expected Result**: 
   ```
   ❌ Invalid username format. Must be a valid email address (e.g., user@example.com)
   ```

### Test 4: Invalid Password (Too Short)

1. Enter:
   ```
   Username: demo@example.com
   Password: short
   Mode: mock
   ```
2. Click "🔌 Test Connection"
3. **Expected Result**: 
   ```
   ❌ Invalid password. Must be at least 8 characters long
   ```

### Test 5: Invalid Password (Very Short)

1. Enter:
   ```
   Username: demo@example.com
   Password: 123
   Mode: mock
   ```
2. Click "🔌 Test Connection"
3. **Expected Result**: 
   ```
   ❌ Invalid password. Must be at least 8 characters long
   ```

### Test 6: Valid Format (Should Pass)

1. Enter:
   ```
   Username: demo@example.com
   Password: password123
   Mode: mock
   ```
2. Click "🔌 Test Connection"
3. **Expected Result**: 
   ```
   ✅ Mock mode: Credentials format validated (not verified against real Salesforce)
   ```

## Why "demo@example.com" Passes

`demo@example.com` is a **valid email format**:
- Has username part: `demo`
- Has @ symbol: `@`
- Has domain: `example`
- Has extension: `.com`

The validation checks **format**, not whether the email exists or is a real Salesforce account.

## Mock Mode vs Live Mode

### Mock Mode
- ✅ Validates email format
- ✅ Validates password length
- ❌ Does NOT check if credentials exist in Salesforce
- ❌ Does NOT connect to real Salesforce
- Purpose: Testing the interface

### Live Mode
- ✅ Validates email format
- ✅ Validates password length
- ✅ Requires security token
- ✅ Would connect to real Salesforce (if implemented)
- Purpose: Real Salesforce connection

## What "Random Credentials" Means

If you want to test with truly random/invalid credentials, use:

### Invalid Examples
```
Username: asdfghjkl          → No @ symbol
Username: 12345              → No @ symbol
Username: random             → No @ symbol
Username: test@              → Incomplete
Username: @test.com          → Missing username
Password: abc                → Too short (3 chars)
Password: 1234               → Too short (4 chars)
Password: pass               → Too short (4 chars)
```

### Valid Format Examples (Will Pass)
```
Username: anything@domain.com    → Valid format
Username: random@test.org        → Valid format
Username: xyz@abc.net            → Valid format
Password: 12345678               → Valid (8+ chars)
Password: randompass             → Valid (10 chars)
Password: anythinghere           → Valid (12 chars)
```

## Quick Test Script

Run this to see validation in action:

```bash
cd MultiAgent/multi_agent_salesforce
python test_validation.py
```

This will test all scenarios automatically.

## Summary

The validation is working correctly! It validates **format**, not **existence**.

- ✅ `demo@example.com` is a valid email format → Passes
- ❌ `randomtext` is not a valid email format → Fails
- ✅ `password123` is 11 characters → Passes
- ❌ `short` is 5 characters → Fails

To see validation fail, you must use credentials that don't match the format rules.
