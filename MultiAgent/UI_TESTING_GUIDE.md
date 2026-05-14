# UI Testing Guide - RAG-Enhanced Multi-Agent System

## 🎯 How to Test the Agent from the UI

### Step 1: Start the UI

Open your terminal and run:

```bash
cd MultiAgent/multi_agent_salesforce
streamlit run ui/rag_app.py
```

The UI will open in your browser at `http://localhost:8501`

### Step 2: Choose Your Testing Mode

The UI has **3 modes** in the sidebar:

#### Mode 1: 💬 RAG Q&A (Recommended to start)
- **What it does**: Ask questions and get answers from knowledge base
- **Best for**: Testing RAG retrieval and question answering

#### Mode 2: 📋 Requirement Analysis
- **What it does**: Analyze Salesforce requirements with RAG context
- **Best for**: Testing the full pipeline with RAG enhancement

#### Mode 3: 📊 System Status
- **What it does**: View system status and statistics
- **Best for**: Checking if everything is working

---

## 🧪 Test Scenarios

### Test 1: Check System Status (Start Here!)

1. **Select Mode**: Click "📊 System Status" in sidebar
2. **What to check**:
   - Knowledge Base: Shows number of documents
   - Sessions: Shows active sessions
   - Components: All should show "✅ Ready"

**Expected Result**:
- If documents = 0: System works but RAG won't have context
- If documents > 0: System fully ready for RAG queries

---

### Test 2: Ask a Simple Question (RAG Q&A)

1. **Select Mode**: Click "💬 RAG Q&A" in sidebar
2. **Configure** (in sidebar):
   - Organization ID: `demo_org` (or your org)
   - Enable RAG Context: ✅ Checked
   - Top K Results: `5`
3. **Ask a question** in the chat:
   ```
   What is Salesforce?
   ```
4. **What to expect**:
   - If documents exist: Answer with sources
   - If no documents: Generic answer or "insufficient context"

**Expected Result**:
```
Answer: [Your answer here]
🎯 Confidence: high/medium/low
📚 Sources: X sources used
```

---

### Test 3: Analyze a Requirement

1. **Select Mode**: Click "📋 Requirement Analysis" in sidebar
2. **Configure** (in sidebar):
   - Username: `demo@example.com`
   - Password: `demo123`
   - Connection Mode: `mock`
   - Enable RAG Context: ✅ Checked
   - Organization ID: `demo_org`
3. **Enter requirement**:
   ```
   Create a Lightning Web Component that displays account information 
   with real-time updates. Show account name, industry, annual revenue, 
   and related contacts.
   ```
4. **Click**: "🚀 Run Analysis"
5. **Watch the stages**:
   - ⏳ Requirement Analysis
   - ⏳ Scope Understanding
   - ⏳ Solution Design

**Expected Result**:
- ✅ All stages complete
- Shows: Business requirements, functional requirements, scope, solution
- If RAG enabled: Shows "🧠 RAG Context Used" with source count

---

### Test 4: Multi-Turn Conversation

1. **Select Mode**: "💬 RAG Q&A"
2. **Ask first question**:
   ```
   What is Apex?
   ```
3. **Ask follow-up**:
   ```
   How do I create an Apex trigger?
   ```
4. **Ask another**:
   ```
   What are best practices?
   ```

**Expected Result**:
- All questions answered
- Chat history preserved
- Session ID maintained across questions

---

## 📋 Testing Checklist

### Basic Functionality
- [ ] UI loads without errors
- [ ] Can switch between 3 modes
- [ ] System Status shows components
- [ ] Can enter text in chat/requirement box

### RAG Q&A Mode
- [ ] Can ask questions
- [ ] Receives answers
- [ ] Shows confidence level
- [ ] Shows source count
- [ ] Can view source details
- [ ] Chat history preserved
- [ ] Can clear chat

### Requirement Analysis Mode
- [ ] Can enter requirement text
- [ ] Can upload file (optional)
- [ ] Pipeline runs through all stages
- [ ] Shows requirement analysis
- [ ] Shows scope understanding
- [ ] Shows solution design
- [ ] Can download JSON results
- [ ] RAG context indicator shows (if enabled)

### System Status Mode
- [ ] Shows document count
- [ ] Shows session count
- [ ] Shows component status
- [ ] Can expand detailed stats

---

## 🐛 Troubleshooting

### Issue: "No documents in knowledge base"
**Solution**: Add documents first
```bash
cd MultiAgent/multi_agent_salesforce
python -c "from knowledge_base.ingestion import IngestionPipeline; p=IngestionPipeline(); p.ingest_pdfs(org_id='demo_org')"
```

### Issue: "Module not found" errors
**Solution**: Install dependencies
```bash
pip install streamlit
pip install -r requirements.txt
```

### Issue: UI won't start
**Solution**: Check if port 8501 is available
```bash
# Try a different port
streamlit run ui/rag_app.py --server.port 8502
```

### Issue: "Connection failed" in live mode
**Solution**: Use mock mode for testing
- Set Connection Mode to "mock"
- Use any username/password

### Issue: RAG returns "No answer"
**Solution**: 
1. Check if documents are ingested (System Status)
2. Lower similarity threshold in code if needed
3. Verify org_id matches ingested documents

---

## 📸 What You Should See

### System Status Screen
```
📊 System Status

📚 Knowledge Base
Documents: 150
Status: ✅ Ready

🔐 Sessions
Active Sessions: 2

⚙️ Components
RAG Engine         ✅ Ready
Session Manager    ✅ Ready
Memory Manager     ✅ Ready
Pipeline          ✅ Ready
Vector Store      ✅ Ready
```

### RAG Q&A Screen
```
💬 Ask Questions from Knowledge Base

[Chat interface with messages]

User: What is Apex?