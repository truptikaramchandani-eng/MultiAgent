🚀 New Requirement: Multi-Org Salesforce RAG Multi-Agent System (Parallel Execution)
🎯 Objective

Enhance the existing sequential single-org agent pipeline into a multi-org, RAG-powered, parallel multi-agent system that:

Connects multiple Salesforce orgs
Supports parallel conversations (multi-window)
Uses Salesforce Knowledge Base (PDFs + metadata)
Maintains conversation memory/history
Enforces Salesforce-only responses (guardrails)
Provides real-time agent execution visibility
Delivers an ERP-grade UI experience
🔁 Current vs New System
Capability	Current System	New System
Salesforce Orgs	Single	Multiple
Execution	Sequential	Parallel
Knowledge	Static input	RAG (PDF + Metadata)
Conversations	Single	Multi-session
Memory	No	Yes
UI	Basic	ERP-grade
Guardrails	No	Yes (Salesforce-only)
🧠 High-Level Architecture
                ┌──────────────────────────┐
                │        UI Layer          │
                │ (Multi-Session Panels)   │
                └─────────┬────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
  Requirement Chat   Q&A Chat         History Panel
 (Agent Pipeline)   (RAG Agent)       (Memory Store)
        │                 │
        └─────────┬───────┘
                  │
         ┌────────▼────────┐
         │   Orchestrator   │
         │ (Parallel Exec)  │
         └────────┬────────┘
                  │
   ┌──────────────┼──────────────┐
   │              │              │
Agent Pipeline   RAG Engine   Memory Manager
   │              │              │
   │        ┌─────▼─────┐        │
   │        │ Vector DB │        │
   │        │ (Chroma)  │        │
   │        └─────┬─────┘        │
   │              │              │
   │      Salesforce Metadata APIs
   │              │
   └────── Multi-Org Connector ──────┘
🔗 Multi-Org Salesforce Integration
Input Required Per Org
Username
Password
Security Token
Features
Connect multiple orgs simultaneously
Maintain org isolation
Tag data per org
Fetch:
Objects
Fields
Relationships
Metadata
📚 RAG Knowledge Base
Source
/raw_pdfs/ folder
Salesforce documentation
Org metadata
Processing
Parse PDFs
Chunk data
Generate embeddings
Store in ChromaDB
Folder Structure (Expected)
knowledge_base/

├── raw_pdfs/
├── processed_chunks/
├── embeddings/
├── vector_store/
│   └── chroma.sqlite3
⚡ Parallel Execution Requirement
Behavior
Multiple chat windows run simultaneously
Example:
Window	Function
Window 1	Requirement → Scope → Solution
Window 2	General Salesforce Q&A
Implementation
Async execution (asyncio)
Independent session IDs
Shared memory store
🤖 Agent System Enhancements
1. Pipeline Agent (Same as Existing)

Still runs sequential:

Requirement → Scope → Solution
2. RAG Q&A Agent (NEW)
Input:
User query
Context from:
PDFs
Metadata
Past conversation
Output:
Context-aware Salesforce answer
3. Memory-Aware Agent (NEW)

Supports:

"Based on previous answer..."
Context chaining
Session continuity
🧾 Conversation Memory
Requirements
Store:
Queries
Responses
Agent outputs
Structure
memory/

├── session_1.json
├── session_2.json
Features
Retrieve past context
Feed into next query
Multi-session isolation
🧠 Execution Visibility (UI Requirement)

While running pipeline, show:

[✔] Requirement Analysis - Running...
[✔] Scope Understanding - Running...
[✔] Solution Design - Running...

Progress indicators required.

🚫 Guardrails (STRICT)
Rule

System must respond ONLY within Salesforce domain

Reject:
Java backend design
Non-Salesforce tech stacks
Generic programming answers
Accept:
Apex
LWC
Flows
Salesforce Clouds
🖥️ ERP UI Requirements
Layout
Left Sidebar
Dashboard
Requirement Workspace
Q&A Workspace
History
Connected Orgs
Main Area

Split view:

Left Panel	Right Panel
Requirement Pipeline	Q&A Chat
Right Sidebar
Connected Orgs
Session History
Running Tasks
🎨 Color Palette
#091413 → Primary Background (Dark)
#285A48 → Sidebar / Cards
#408A71 → Buttons / Highlights
#B0E4CC → Text / Accent
💡 Suggestions

✔ Excellent for ERP
✔ Dark theme reduces strain
✔ Green = trust, enterprise feel

⚠ Improvements
Increase contrast for accessibility
Add hover states
Use gradients for depth
Add subtle shadows

multi_agent_salesforce/

├── agents/                          # All agents (modular)
│   ├── requirement_agent/
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   ├── schema.py
│   │   ├── formatter.py
│   │   ├── tools.py
│   │   └── tool_impl.py
│   │
│   ├── scope_agent/
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   ├── schema.py
│   │   ├── formatter.py
│   │   ├── tools.py
│   │   └── tool_impl.py
│   │
│   ├── solution_agent/
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   ├── schema.py
│   │   ├── formatter.py
│   │   ├── tools.py
│   │   └── tool_impl.py
│   │
│   └── rag_agent/                   # 🔥 NEW (Q&A + RAG)
│       ├── agent.py
│       ├── prompt.py
│       ├── schema.py
│       ├── formatter.py
│       ├── tools.py
│       └── tool_impl.py
│
├── core/                            # System brain
│   ├── planner.py                   # Existing (sequential flow)
│   ├── executor.py                  # Existing
│   ├── pipeline.py                  # Existing pipeline runner
│   ├── registry.py                  # Tool registry
│   │
│   ├── orchestrator.py              # 🔥 NEW (parallel execution controller)
│   ├── session_manager.py           # 🔥 NEW (multi-chat sessions)
│   ├── memory_manager.py            # 🔥 NEW (context/history)
│   ├── context_builder.py           # 🔥 NEW (build prompt context)
│   └── guardrails.py                # 🔥 NEW (Salesforce-only enforcement)
│
├── multi_org/                       # 🔥 NEW (multi-org connection layer)
│   ├── connector.py                 # Login (username/password/token)
│   ├── org_registry.py              # Manage multiple orgs
│   ├── metadata_cache.py            # Cache metadata per org
│   └── auth_helper.py               # Auth utilities
│
├── knowledge_base/                  # 🔥 NEW (RAG system)
│   ├── raw_pdfs/                    # Input PDFs (you already have)
│   ├── processed_chunks/            # Parsed + chunked text
│   ├── embeddings/                  # Stored embeddings (optional cache)
│   ├── vector_store/                # Chroma / FAISS
│   │   └── chroma.sqlite3
│   │
│   ├── ingestion/
│   │   ├── ingest_pipeline.py       # Full ingestion flow
│   │   ├── pdf_parser.py
│   │   ├── chunking.py
│   │   └── cleaner.py
│   │
│   └── retriever/
│       ├── retriever.py             # Query interface
│       └── ranking.py               # Re-ranking logic
│
├── shared_tools/                    # Shared logic across agents
│   ├── salesforce_tool.py           # Metadata fetch
│   ├── document_parser.py
│   ├── metadata_helper.py
│   │
│   ├── rag_tool.py                  # 🔥 Vector DB query
│   ├── embedding_tool.py            # 🔥 Embedding generation
│   ├── memory_tool.py               # 🔥 Memory access helpers
│   └── logging_tool.py
│
├── ui/                              # UI Layer (ERP-style)
│   ├── app.py                       # Main entry (Streamlit/React wrapper)
│   │
│   ├── components/
│   │   ├── sidebar.py               # Navigation
│   │   ├── org_connector.py         # Connect Salesforce orgs
│   │   ├── chat_window.py           # Chat UI
│   │   ├── pipeline_view.py         # Requirement → Scope → Solution UI
│   │   ├── rag_chat_view.py         # Q&A UI
│   │   ├── history_panel.py         # Session history
│   │   ├── status_tracker.py        # Running indicators
│   │   └── theme.py                 # Colors + styling
│   │
│   └── assets/
│       ├── styles.css
│       └── icons/
│
├── memory/                          # 🔥 Persistent conversation storage
│   ├── sessions/
│   │   ├── session_1.json
│   │   ├── session_2.json
│   │   └── ...
│   │
│   └── summaries/                   # Optional compressed memory
│
├── logs/                            # System logs
│   ├── app.log
│   ├── agent.log
│   └── error.log
│
├── configs/                         # 🔥 Configurations
│   ├── settings.yaml
│   ├── model_config.py
│   └── org_config.json
│
├── tests/                           # 🔥 Optional but recommended
│   ├── test_agents.py
│   ├── test_rag.py
│   └── test_pipeline.py
│
├── requirements.txt
├── README.md
└── main.py                          # Entry point

⚙️ Core Components (NEW)
orchestrator.py
Handles parallel execution
Routes requests to:
Pipeline Agent
RAG Agent
memory_manager.py
Stores conversation history
Retrieves past context
rag_tool.py
Query vector DB
Return relevant chunks
🧪 Success Criteria

✅ Multiple Salesforce orgs connected
✅ Parallel chat execution works
✅ RAG retrieves correct context
✅ Memory works across sessions
✅ UI shows live execution steps
✅ Strict Salesforce-only responses
✅ ERP UI looks professional