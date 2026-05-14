# How to Run the RAG-Enhanced Multi-Agent System

## 🚀 Quick Start (3 Steps)

### Step 1: Navigate to the directory
```bash
cd MultiAgent/multi_agent_salesforce
```

### Step 2: Run the agent
```bash
python run_agent.py
```

### Step 3: Choose what to do
The agent will show you a menu with options:
1. Analyze a Salesforce requirement (with RAG)
2. Ask a question (RAG Q&A)
3. View session history
4. Check system status
5. Exit

## 📋 What You Can Do

### Option 1: Analyze Requirements
Analyzes Salesforce requirements using the multi-agent pipeline with RAG context.

**Example:**
```
Requirement: Create a Lightning Web Component that displays account 
information with real-time updates
```

**Output:**
- Requirement analysis
- Scope understanding
- Solution design
- RAG context from knowledge base

### Option 2: Ask Questions
Ask questions and get answers from your knowledge base using RAG.

**Example:**
```
Question: How do I create a custom object in Salesforce?
```

**Output:**
- Answer from knowledge base
- Confidence level
- Source documents used

### Option 3: View History
See all messages in your current session.

### Option 4: Check Status
View system status including:
- Number of documents in knowledge base
- Active sessions
- Component status

## 📚 Adding Documents to Knowledge Base

To enable RAG queries, you need to add documents first:

### Method 1: Using Python
```python
from knowledge_base.ingestion import IngestionPipeline
from pathlib import Path

# Place PDFs in raw_pdfs/ folder, then:
pipeline = IngestionPipeline()
stats = pipeline.ingest_pdfs(org_id="your_org")

print(f"Ingested {stats.successful_files} files")
```

### Method 2: Using Command Line
```bash
# Place PDFs in raw_pdfs/ folder, then:
python -c "from knowledge_base.ingestion import IngestionPipeline; p=IngestionPipeline(); p.ingest_pdfs(org_id='your_org')"
```

## 🎯 Example Session

```
$ python run_agent.py

================================================================================
RAG-Enhanced Multi-Agent System
================================================================================

This system can:
  1. Analyze Salesforce requirements with RAG context
  2. Answer questions from your knowledge base
  3. Track conversation history across sessions
================================================================================

⏳ Initializing system...
✅ System ready!

Enter your org ID (or press Enter for 'demo_org'): my_org

✓ Using org: my_org

What would you like to do?
  1. Analyze a Salesforce requirement (with RAG)
  2. Ask a question (RAG Q&A)
  3. View session history
  4. Check system status
  5. Exit

Choose an option (1-5): 2

--------------------------------------------------------------------------------
RAG Q&A
--------------------------------------------------------------------------------

Ask a question about Salesforce (or 'back' to return):
Example: How do I create a custom object?

Question: What is Apex?

⏳ Searching knowledge base...

✅ Answer:
--------------------------------------------------------------------------------
Apex is a strongly typed, object-oriented programming language that allows 
developers to execute flow and transaction control statements on the Salesforce 
platform...
--------------------------------------------------------------------------------

Confidence: high
Sources: 3

📚 Top Sources:
  1. Score: 0.892
     Apex is a strongly typed, object-oriented programming language for...
  2. Score: 0.845
     Salesforce Apex enables developers to add business logic to system...
  3. Score: 0.823
     Apex code can be initiated by Web service requests and from triggers...
```

## 🔧 Troubleshooting

### "No documents in knowledge base"
**Solution:** Add PDFs to the `raw_pdfs/` folder and run ingestion (see above).

### "Module not found" errors
**Solution:** Make sure you're in the correct directory:
```bash
cd MultiAgent/multi_agent_salesforce
```

### "No running event loop" errors
**Solution:** This is handled automatically. If you see warnings, they're safe to ignore.

## 📖 Alternative Ways to Run

### Method 1: Interactive Script (Recommended)
```bash
python run_agent.py
```

### Method 2: System Test
```bash
python test_system.py
```

### Method 3: Integration Example
```bash
python integration_example.py
```
(Note: This requires user input - choose option 1)

### Method 4: Python Code
```python
import asyncio
from core.rag_pipeline import RAGEnhancedPipeline

pipeline = RAGEnhancedPipeline()

# Ask a question
response = asyncio.run(pipeline.query_rag(
    query="What is Salesforce?",
    org_id="my_org"
))

print(response['answer'])
```

## 🎓 Tips

1. **Start with Option 4** to check system status
2. **Add documents first** if you want RAG to work
3. **Use the same org_id** for related queries
4. **Session history** persists across the conversation
5. **Press Ctrl+C** to exit anytime

## 📊 System Requirements

- Python 3.8+
- All dependencies installed (see requirements.txt)
- Optional: PDFs in raw_pdfs/ for RAG functionality

## ✅ You're Ready!

Just run:
```bash
python run_agent.py
```

And start interacting with your RAG-enhanced multi-agent system! 🚀
