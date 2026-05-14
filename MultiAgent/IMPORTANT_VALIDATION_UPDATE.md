# 🔒 Important: Credential Validation Update

## What Changed?

The system now validates credentials **properly** even in mock mode. Invalid credentials will be **rejected**.

## ⚠️ CRITICAL: Use the Correct App

There are **TWO** Streamlit apps running:

### ✅ CORRECT APP (Port 8505)
**URL**: http://localhost:8505
**File**: `ui/working_chat.py`
**Features**:
- ✅ Full credential validation
- ✅ Test Connection button
- ✅ Connection mode selector (Mock/Live)
- ✅ Visual indicators
- ✅ Proper error messages

### ❌ OLD TEST APP (Port 8504)
**URL**: http://localhost:8504
**File**: `test_chat_simple.py`
**Features**:
- ❌ No credential validation
- ❌ No Test Connection button
- ❌ No configuration panel
- ⚠️ This is for internal testing only

## 🎯 How to Use the Correct App

1. **Open the correct URL**: http://localhost:8505
2. **Click on the sidebar** → ⚙️ Configuration
3. **Select Connection Mode**:
   - **Mock Mode** (default): For testing without real Salesforce
   - **Live Mode**: For real Salesforce connection

4. **Enter Credentials**:
   - **Username**: Must be valid email (e.g., `user@example.com`)
   - **Password**: Minimum 8 characters
   - **Security Token**: Required for Live mode only

5. **Click "🔌 Test Connection"**

## ✅ Valid Credentials Examples

### Mock Mode
```
Username: demo@example.com
Password: password123
Security Token: (leave empty or any value)
Mode: mock
```

```
Username: test.user@company.com
Password: MySecure123
Security Token: (not required)
Mode: mock
```

### Live Mode
```
Username: your.email@salesforce.com
Password: YourPassword123
Security Token: abc123xyz456
Mode: live
```

## ❌ Invalid Credentials (Will Be Rejected)

### Invalid Username Format
```
❌ invalid          → Not an email
❌ user@            → Incomplete email
❌ @domain.com      → Missing username
❌ user domain.com  → Missing @ symbol
```

### Invalid Password
```
❌ short    → Less than 8 characters
❌ pass     → Too short
❌ 123      → Too short
```

## 🧪 Testing the Validation

### Test 1: Invalid Email
1. Enter username: `invalid`
2. Enter password: `password123`
3. Click Test Connection
4. **Expected**: ❌ Error: "Invalid username format. Must be a valid email address"

### Test 2: Short Password
1. Enter username: `user@example.com`
2. Enter password: `short`
3. Click Test Connection
4. **Expected**: ❌ Error: "Invalid password. Must be at least 8 characters long"

### Test 3: Valid Credentials (Mock)
1. Enter username: `demo@example.com`
2. Enter password: `password123`
3. Select mode: `mock`
4. Click Test Connection
5. **Expected**: ✅ Success: "Mock mode: Credentials format validated (not verified against real Salesforce)"

### Test 4: Valid Credentials (Live, no token)
1. Enter username: `demo@example.com`
2. Enter password: `password123`
3. Select mode: `live`
4. Leave security token empty
5. Click Test Connection
6. **Expected**: ❌ Error: "Security token is required for live mode"

## 🐛 Debug Information

The Test Connection button now includes a "Debug Info" expander that shows:
- Full validation result
- Status code
- Error messages
- Connection mode
- All returned data

**To view debug info**:
1. Click Test Connection
2. Expand the "Debug Info" section below the result
3. Review the JSON output

## 🔄 Module Reloading

The app now **automatically reloads** validation modules when you click Test Connection, ensuring you always get the latest validation logic without restarting the app.

## 📊 Visual Indicators

### Main Interface Badge
At the top of the chat interface, you'll see:
- 🧪 **Mock Mode** - Using simulated Salesforce data for testing
- 🔴 **Live Mode** - Connected to real Salesforce

### Configuration Panel Warnings
- **Mock Mode**: Blue info box explaining it's for testing only
- **Live Mode**: Yellow warning box reminding you it's a real connection

## 🚨 Troubleshooting

### Issue: "Still showing connected with invalid username"

**Solution**:
1. Verify you're on the **correct app**: http://localhost:8505
2. Check the URL bar - it should show port **8505**, not 8504
3. If on wrong port, close that tab and open http://localhost:8505
4. Clear browser cache (Ctrl+Shift+R or Cmd+Shift+R)
5. Try the test again

### Issue: "Changes not appearing"

**Solution**:
1. The app auto-reloads modules on each Test Connection click
2. If still not working, refresh the browser page (F5)
3. Check the "Debug Info" expander to see actual validation results

### Issue: "Can't find Configuration section"

**Solution**:
1. Look in the **sidebar** (left side of screen)
2. Scroll down past the chat sessions
3. Click on "⚙️ Configuration" to expand it
4. If sidebar is collapsed, click the arrow in top-left to expand it

## 📝 Summary

| Aspect | Old Behavior | New Behavior |
|--------|-------------|--------------|
| Username | Any text accepted | Must be valid email |
| Password | Any text accepted | Minimum 8 characters |
| Mock Mode | No validation | Format validation |
| Live Mode | Basic check | Full validation + token required |
| Error Messages | Generic | Specific and helpful |
| Visual Feedback | None | Mode badges and warnings |
| Test Button | None | Full test with debug info |

## ✨ Next Steps

1. **Close any tabs** showing port 8504
2. **Open** http://localhost:8505
3. **Test the validation** with invalid credentials
4. **Verify** you see proper error messages
5. **Test again** with valid credentials
6. **Start using** the chat with confidence!

---

**Need Help?**
- Check the Debug Info expander after clicking Test Connection
- Review the full validation guide: `CREDENTIAL_VALIDATION_GUIDE.md`
- Run the test script: `python test_validation.py`
