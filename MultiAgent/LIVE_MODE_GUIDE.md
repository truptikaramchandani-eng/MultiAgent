# 🔴 Live Mode - Connect to Real Salesforce Org

## ✅ What's New

1. **Test Connection Button** - Back in the sidebar
2. **Real Metadata Fetching** - Gets ALL objects (standard + custom)
3. **Metadata Caching** - Fetches once, uses for all queries

## 🚀 How to Connect to Your Real Org

### Step 1: Switch to Live Mode

1. Open http://localhost:8505
2. In sidebar, select **Connection Mode**: `live`
3. Select **Org Type**: `production` or `sandbox`

### Step 2: Enter Your Credentials

**For Production Org**:
```
Username: your.email@company.com
Password: YourPassword123
Security Token: your_security_token
Org Type: production
```

**For Sandbox Org**:
```
Username: your.email@company.com.sandboxname
Password: YourPassword123
Security Token: your_security_token
Org Type: sandbox
```

### Step 3: Test Connection

1. Click **🔌 Test Connection** button
2. Wait for connection test
3. If successful, metadata will be fetched automatically
4. You'll see: "📊 Metadata loaded: X custom objects, Y standard objects"

### Step 4: Ask Questions

Now you can ask:
- "List all custom objects"
- "Show me the Account object"
- "What custom objects do I have?"

The system will use the REAL metadata from your org!

## 🔑 Getting Your Security Token

### Production Org:
1. Log into https://login.salesforce.com
2. Click profile → **Settings**
3. **My Personal Information** → **Reset My Security Token**
4. Check your email for the token

### Sandbox Org:
1. Log into https://test.salesforce.com
2. Click profile → **Settings**
3. **My Personal Information** → **Reset My Security Token**
4. Check your email for the token

## 📊 What Gets Fetched

When you click Test Connection in Live mode:

1. **Authenticates** with Salesforce
2. **Gets global describe** - lists ALL objects
3. **Fetches details** for:
   - All 5 standard objects (Account, Contact, Opportunity, Case, Lead)
   - Up to 50 custom objects (to avoid timeout)
4. **Caches metadata** in session for fast queries

## 🎯 Example Workflow

### 1. Connect
```
Mode: live
Org Type: production
Username: admin@acme.com
Password: MyPassword123
Security Token: abc123xyz456

Click: Test Connection
```

### 2. See Confirmation
```
✅ Connected to Production org: Acme Corporation
📊 Metadata loaded: 15 custom objects, 5 standard objects
```

### 3. Ask Questions
```
You: "List all custom objects"

Response:
**Salesforce Org Metadata**

**Custom Objects:** 15
- Product_Catalog__c
- Inventory_Item__c
- Shipping_Order__c
- Customer_Feedback__c
... (and 11 more)

**Standard Objects:** 5
- Account
- Contact
- Opportunity
- Case
- Lead
```

## ⚠️ Important Notes

### Mock Mode vs Live Mode

**Mock Mode**:
- ✅ No credentials needed
- ✅ Fast
- ❌ Only shows 5 standard objects
- ❌ No custom objects
- ❌ Sample data only

**Live Mode**:
- ✅ Shows ALL your custom objects
- ✅ Real org data
- ✅ Accurate metadata
- ⚠️ Requires valid credentials
- ⚠️ Requires security token

### Performance

- **First connection**: Takes 5-10 seconds to fetch metadata
- **Subsequent queries**: Instant (uses cached metadata)
- **Metadata refresh**: Click Test Connection again

### Limits

- Fetches up to **50 custom objects** (to avoid timeout)
- If you have more than 50, the first 50 will be fetched
- Standard objects always included

## 🐛 Troubleshooting

### "Invalid username, password, or security token"
**Solution**:
- Check username format
- Verify password
- Reset security token
- Ensure correct org type selected

### "simple-salesforce library not installed"
**Solution**:
```bash
pip install simple-salesforce
```

### "Connection timeout"
**Solution**:
- Check internet connection
- Try again
- Check firewall settings

### Still shows 0 custom objects in Live mode
**Solution**:
1. Verify you clicked **Test Connection** button
2. Check for success message
3. Look for "📊 Metadata loaded" confirmation
4. If not shown, check error message

## ✅ Success Checklist

- [ ] Switched to Live mode
- [ ] Selected correct org type (production/sandbox)
- [ ] Entered valid credentials
- [ ] Clicked Test Connection button
- [ ] Saw success message
- [ ] Saw metadata loaded confirmation
- [ ] Asked a question
- [ ] Got response with real data

## 🎉 You're Connected!

Once you see:
```
✅ Connected to Production org: Your Org Name
📊 Metadata loaded: X custom objects, Y standard objects
```

You're ready to query your real Salesforce org!

## 📝 Summary

| Feature | Mock Mode | Live Mode |
|---------|-----------|-----------|
| Custom Objects | 0 | ✅ All (up to 50) |
| Standard Objects | 5 | ✅ 5 |
| Real Data | ❌ | ✅ |
| Credentials Required | ❌ | ✅ |
| Security Token Required | ❌ | ✅ |
| Speed | Fast | 5-10s first time |

**Now go connect to your real org!** 🚀
