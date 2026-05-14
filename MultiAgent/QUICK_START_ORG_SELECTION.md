# 🚀 Quick Start: Salesforce Org Selection

## 📍 Access the App

Open: **http://localhost:8505**

## 🎯 Quick Setup

### Step 1: Open Configuration
- Click sidebar → **⚙️ Configuration**

### Step 2: Select Options
- **Connection Mode**: Choose `mock` or `live`
- **Org Type**: Choose `production` or `sandbox`

### Step 3: Enter Credentials
- **Username**: `your.email@company.com`
- **Password**: `YourPassword123` (8+ chars)
- **Security Token**: Required for Live mode only

### Step 4: Test Connection
- Click **🔌 Test Connection**

## 🧪 Quick Test (Mock Mode)

```
Connection Mode: mock
Org Type: production
Username: demo@example.com
Password: password123
Security Token: (leave empty)
```

Click Test Connection → Should see: ✅ Success

## 🔴 Real Connection (Live Mode)

### Prerequisites
```bash
pip install simple-salesforce
```

### Production Org
```
Connection Mode: live
Org Type: production
Username: your.email@company.com
Password: YourPassword123
Security Token: abc123xyz456
```

### Sandbox Org
```
Connection Mode: live
Org Type: sandbox
Username: your.email@company.com.sandboxname
Password: YourPassword123
Security Token: abc123xyz456
```

## 🔑 Get Security Token

1. Log into Salesforce
2. Click profile → **Settings**
3. **My Personal Information** → **Reset My Security Token**
4. Check your email

## 📊 What You'll See

### Mock Mode Success
```
✅ Mock mode: Credentials format validated (simulating production org)
```

### Live Mode Success
```
✅ Connected to Production org: Your Company Name
```

### Error Example
```
❌ Invalid username format. Must be a valid email address
```

## 🎨 Visual Indicators

**Top of Chat**:
- 🧪 Mock Mode badge
- 🔴 Live Mode badge

**Configuration Panel**:
- Blue info box (Mock mode)
- Yellow warning box (Live mode)

## ⚡ Quick Tips

1. **Start with Mock**: Test the interface first
2. **Use Sandbox**: Test with sandbox before production
3. **Check Org Type**: Production vs Sandbox selection matters
4. **Sandbox Username**: Usually ends with `.sandboxname`
5. **Debug Info**: Expand "Debug Info" to see full details

## 🆘 Common Issues

| Issue | Solution |
|-------|----------|
| "Invalid username format" | Use email format: `user@domain.com` |
| "Password too short" | Use 8+ characters |
| "Security token required" | Get token from Salesforce settings |
| "Invalid credentials" | Check username, password, token, org type |
| "Library not installed" | Run `pip install simple-salesforce` |

## 📚 Full Documentation

- **Complete Guide**: `SALESFORCE_ORG_TYPE_GUIDE.md`
- **Technical Details**: `SALESFORCE_ORG_FEATURE_SUMMARY.md`
- **Validation Guide**: `CREDENTIAL_VALIDATION_GUIDE.md`

## ✅ Checklist

- [ ] App running on http://localhost:8505
- [ ] Configuration panel opened
- [ ] Connection mode selected
- [ ] Org type selected
- [ ] Credentials entered
- [ ] Test connection clicked
- [ ] Success message received

## 🎉 You're Ready!

Start asking questions about your Salesforce org!
