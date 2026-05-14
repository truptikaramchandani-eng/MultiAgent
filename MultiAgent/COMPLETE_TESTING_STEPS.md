# Complete Testing Steps - RAG Agent UI

## 🎯 Quick Start (5 Minutes)

### Step 1: Open Terminal
```bash
cd MultiAgent/multi_agent_salesforce
```

### Step 2: Start the UI
```bash
streamlit run ui/rag_app.py
```

**What happens**: Browser opens at `http://localhost:8501`

### Step 3: Test System Status
1. In the sidebar, click **"📊 System Status"**
2. Look at the screen - you should see:
   - 📚 Knowledge Base: Shows document count
   - 🔐 Sessions: Shows active sessions  
   - ⚙️ Components: All should be "✅ Ready"

**✅ Success**: If you see this screen, the system is working!

### Step 4: Test RAG Q&A
1. In the sidebar, click **"💬 RAG Q&A"**
2. In the chat box at the bottom, type:
   ```
   What is Salesforce?
   ```
3. Press Enter

**✅ Success**: You get an answer (even if it says "insufficient context")

### Step 5: Test Requirement Analysis
1. In the sidebar, click **"📋 Requirement Analysis"**
2. In the text box, paste:
   ```
   Create a Lightning Web Component for account management
   ```
3. Click **"🚀 Run Analysis"**
4. Watch the stages complete:
   - ⏳ → 🔄 → ✅ Requirement Analysis
   - ⏳ → 🔄 → ✅ Scope Understanding
   - ⏳ → 🔄 → ✅ Solution Design

**✅ Success**: All stages show ✅ and you see results

---

## 📋 Detailed Testing Scenarios

### Scenario 1: First Time User (No Documents)

**Steps**:
1. Start UI: `streamlit run ui/rag_app.py`
2. Go to "📊 System Status"
3. See: "Documents: 0" and "⚠️ Empty"
4. Go to "💬 RAG Q&A"
5. Ask: "What is Apex?"
6. Get: Generic answer or "insufficient context"

**This is normal!** The system works, but needs documents for RAG.

**To add documents**:
```bash
# In a new terminal
cd MultiAgent/multi_agent_salesforce
python -c "from knowledge_base.ingestion import IngestionPipeline; p=IngestionPipeline(); p.ingest_pdfs(org_id='demo_org')"
```

---

### Scenario 2: Testing with Documents

**Prerequisites**: Documents ingested (see above)

**Steps**:
1. Go to "📊 System Status"
2. Verify: "Documents: X" (where X > 0)
3. Go to "💬 RAG Q&A"
4. Configure in sidebar:
   - Organization ID: `demo_org`
   - Enable RAG Context: ✅
   - Top K Results: `5`
5. Ask questions:
   ```
   Question 1: What is Apex?
   Question 2: How do I create a custom object?
   Question 3: What are Lightning Web Components?
   ```

**Expected Results**:
- Each answer shows:
  - 🎯 Confidence: high/medium/low
  - 📚 Sources: X sources
  - Expandable source details

---

### Scenario 3: Full Pipeline Test

**Steps**:
1. Go to "📋 Requirement Analysis"
2. Configure sidebar:
   - Username: `demo@example.com`
   - Password: `demo123`
   - Connection Mode: `mock`
   - Enable RAG Context: ✅
   - Organization ID: `demo_org`
3. Enter requirement:
   ```
   We need a custom Lightning Web Component that displays account 
   information with real-time updates. The component should show 
   account name, industry, annual revenue, and a list of related 
   contacts. Users should be able to refresh the data manually.
   ```
4. Click "🚀 Run Analysis"
5. Wait for completion (30-60 seconds)

**Expected Results**:
- ✅ Pipeline completed successfully
- Shows "🧠 RAG Context Used" (if documents exist)
- Displays:
  - 1️⃣ Requirement Analysis (business reqs, functional reqs, users, entities)
  - 2️⃣ Scope Understanding (in scope, out of scope, assumptions)
  - 3️⃣ Solution Design (LWC, Apex, Flows, data model)
- Can download JSON results

---

### Scenario 4: Multi-Turn Conversation

**Steps**:
1. Go to "💬 RAG Q&A"
2. Ask Question 1:
   ```
   What is Salesforce?
   ```
3. Wait for answer
4. Ask Question 2 (follow-up):
   ```
   Tell me more about Apex
   ```
5. Ask Question 3:
   ```
   How do I deploy Apex code?
   ```

**Expected Results**:
- All 3 questions answered
- Chat history shows all messages
- Session ID maintained (check bottom of sidebar)
- Can scroll through conversation

---

## 🎨 UI Features to Test

### Sidebar Features
- [ ] Can switch between 3 modes
- [ ] Can enter Organization ID
- [ ] Can toggle "Enable RAG Context"
- [ ] Can adjust "Top K Results" slider
- [ ] Can select Connection Mode (mock/live)
- [ ] Can enter credentials
- [ ] Can select LLM Provider
- [ ] Test Connection button works

### RAG Q&A Features
- [ ] Chat input box appears
- [ ] Can type and send messages
- [ ] Messages appear in chat
- [ ] Answers show confidence level
- [ ] Answers show source count
- [ ] Can expand source details
- [ ] "🗑️ Clear Chat" button works
- [ ] Chat history persists during session

### Requirement Analysis Features
- [ ] Text area for requirements
- [ ] File upload option
- [ ] "🚀 Run Analysis" button
- [ ] Stage indicators update (⏳ → 🔄 → ✅)
- [ ] Results display in 3 sections
- [ ] Can expand "📋 Copy as JSON"
- [ ] "⬇️ Download Results" button works
- [ ] RAG context indicator shows (if enabled)

### System Status Features
- [ ] Shows document count
- [ ] Shows session count
- [ ] Shows component status
- [ ] Can expand detailed stats
- [ ] Warning shows if no documents

---

## 📊 Success Criteria

### ✅ Basic Success
- UI loads without errors
- Can navigate between modes
- System Status shows all components ready
- Can ask questions and get responses

### ✅ Full Success
- Documents ingested (count > 0)
- RAG Q&A returns answers with sources
- Requirement Analysis completes all stages
- Can download results
- Multi-turn conversation works
- Session history preserved

---

## 🐛 Common Issues & Solutions

### Issue 1: UI Won't Start
```
Error: streamlit: command not found
```
**Solution**:
```bash
pip install streamlit
```

### Issue 2: Import Errors
```
ModuleNotFoundError: No module named 'core'
```
**Solution**: Make sure you're in the right directory
```bash
cd MultiAgent/multi_agent_salesforce
streamlit run ui/rag_app.py
```

### Issue 3: No Documents Warning
```
⚠️ No documents in knowledge base
```
**Solution**: This is normal for first run. Add documents:
```bash
# Place PDFs in raw_pdfs/ folder, then:
python -c "from knowledge_base.ingestion import IngestionPipeline; p=IngestionPipeline(); p.ingest_pdfs(org_id='demo_org')"
```

### Issue 4: Port Already in Use
```
Error: Port 8501 is already in use
```
**Solution**: Use a different port
```bash
streamlit run ui/rag_app.py --server.port 8502
```

### Issue 5: Slow Responses
**Cause**: First time loading models
**Solution**: Wait 30-60 seconds for first query. Subsequent queries will be faster.

---

## 📸 Screenshots Guide

### What You Should See:

#### 1. System Status Screen
```
┌─────────────────────────────────────┐
│ 📊 System Status                    │
├─────────────────────────────────────┤
│ 📚 Knowledge Base                   │
│   Documents: 150                    │
│   Status: ✅ Ready                  │
│                                     │
│ 🔐 Sessions                         │
│   Active Sessions: 2                │
│                                     │
│ ⚙️ Components                       │
│   RAG Engine      ✅ Ready          │
│   Session Manager ✅ Ready          │
│   Memory Manager  ✅ Ready          │
│   Pipeline        ✅ Ready          │
│   Vector Store    ✅ Ready          │
└─────────────────────────────────────┘
```

#### 2. RAG Q&A Screen
```
┌─────────────────────────────────────┐
│ 💬 Ask Questions from Knowledge Base│
├─────────────────────────────────────┤
│ 👤 User                             │
│ What is Apex?                       │
│                                     │
│ 🤖 Assistant                        │
│ Apex is a strongly typed...        │
│ 🎯 Confidence: high                 │
│ 📚 Sources: 3                       │
│ [📚 View 3 sources ▼]              │
├─────────────────────────────────────┤
│ Ask a question about Salesforce... │
└─────────────────────────────────────┘
```

#### 3. Requirement Analysis Screen
```
┌─────────────────────────────────────┐
│ 📋 Requirement Analysis with RAG    │
├─────────────────────────────────────┤
│ [Text area with requirement]        │
│                                     │
│ [🚀 Run Analysis]                   │
│                                     │
│ ✅ Requirement Analysis             │
│ ✅ Scope Understanding              │
│ ✅ Solution Design                  │
│                                     │
│ ✅ Pipeline completed successfully! │
│                                     │
│ 🧠 RAG Context Used                 │
│   Sources Used: 5                   │
│   Confidence: high                  │
│                                     │
│ [⬇️ Download Results as JSON]       │
└─────────────────────────────────────┘
```

---

## ✅ Final Checklist

Before reporting success, verify:

- [ ] UI starts without errors
- [ ] Can access all 3 modes
- [ ] System Status shows components
- [ ] Can ask questions in RAG Q&A
- [ ] Can run requirement analysis
- [ ] Results display correctly
- [ ] Can download JSON (if needed)
- [ ] No critical errors in terminal

**If all checked: ✅ System is working correctly!**

---

## 🎉 You're Done!

The RAG-enhanced multi-agent system is now fully tested and operational through the UI!

**Next Steps**:
1. Add your own PDFs to `raw_pdfs/` folder
2. Ingest them using the ingestion pipeline
3. Start asking domain-specific questions
4. Analyze real Salesforce requirements

**Need Help?**
- Check `HOW_TO_RUN.md` for command-line usage
- Check `INTEGRATION_COMPLETE.md` for system overview
- Check `QUICKSTART.md` for quick reference
