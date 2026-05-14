# 🚀 Quick Start Guide - Unified Intelligent Chat

Get started with the Unified Intelligent Chat system in 5 minutes!

## Step 1: Navigate to Project Directory

```bash
cd MultiAgent/multi_agent_salesforce
```

## Step 2: Run the Application

```bash
streamlit run ui/unified_chat_app.py
```

The application will open in your browser at `http://localhost:8501`

## Step 3: Create Your First Chat

1. Click **"➕ New Chat"** in the sidebar
2. A new chat session will be created

## Step 4: Start Asking Questions!

### Try These Example Queries:

#### 📊 Salesforce Org Queries
```
"List all custom objects in my org"
"Show me the fields for Account"
```

#### 🏗️ Requirement Analysis
```
"Create a Lightning Web Component for account management"
"Build an Apex trigger for opportunity updates"
```

#### 📚 Knowledge Base
```
"What is a Lightning Web Component?"
"How do I create a custom object?"
```

#### 💬 General Questions
```
"Hello, how can you help me?"
```

## Step 5: Explore Features

### Session Management
- **Create**: Click "➕ New Chat" to start a new conversation
- **Switch**: Click any chat in the sidebar to switch to it
- **Delete**: Click 🗑️ next to a chat to delete it (with confirmation)

### Message Actions
- **Copy**: Click 📋 to copy assistant responses
- **Regenerate**: Click 🔄 to regenerate the last response

### Configuration
- Click **⚙️ Configuration** in the sidebar
- Enter your Salesforce credentials (optional for mock mode)
- Click "Save Credentials"

## 🎯 What Happens Behind the Scenes?

The system automatically:
1. **Detects your intent** (< 100ms)
2. **Routes to the right handler**:
   - Salesforce metadata queries → Fetch from org
   - Requirements → Run 3-agent pipeline
   - Knowledge questions → Search RAG database
   - General questions → Use LLM
3. **Displays the response** with source attribution
4. **Saves to database** (persistent history)

## 🧪 Test the System

Run integration tests to verify everything works:

```bash
python chat/test_integration.py
```

Expected output:
```
✅ Data model serialization test passed
✅ Storage persistence test passed
✅ Session manager test passed
✅ Intent classification test passed
✅ Context window test passed
✅ Session cleanup test passed
✅ All integration tests passed!
```

## 📊 System Status

Check if everything is working:

1. **Database**: `data/chat_history.db` should be created automatically
2. **Logs**: Check `logs/unified_chat.log` for system logs
3. **Sessions**: Your chats are saved and will persist across restarts

## 🔧 Troubleshooting

### Issue: Streamlit not found
```bash
pip install streamlit
```

### Issue: Database error
```bash
# Reset database
rm data/chat_history.db
# Restart the app - it will recreate the database
```

### Issue: Import errors
```bash
# Make sure you're in the correct directory
cd MultiAgent/multi_agent_salesforce
```

## 🎨 UI Overview

```
┌─────────────────────────────────────────────────────────┐
│ 💬 Unified Intelligent Chat                             │
├──────────────┬──────────────────────────────────────────┤
│ Sidebar      │ Chat Area                                │
│              │                                          │
│ ➕ New Chat  │ 👤 User: List all custom objects        │
│              │                                          │
│ 💬 Chat 1    │ 🤖 Assistant: Here are the custom...   │
│ 💬 Chat 2    │ 📚 Source: Connected Salesforce Org    │
│ 💬 Chat 3    │ [📋 Copy] [🔄 Regenerate]              │
│              │                                          │
│ ⚙️ Config    │ ─────────────────────────────────────   │
│              │                                          │
│              │ Ask anything... [Send]                   │
└──────────────┴──────────────────────────────────────────┘
```

## 📚 Next Steps

- **Read the full documentation**: `MultiAgent/multi_agent_salesforce/README.md`
- **Explore the code**: `MultiAgent/multi_agent_salesforce/chat/`
- **Check implementation details**: `chat/IMPLEMENTATION_SUMMARY.md`

## 🎉 You're Ready!

Start chatting and let the system intelligently route your queries!

---

**Need Help?** Check the troubleshooting section or review the full README.
