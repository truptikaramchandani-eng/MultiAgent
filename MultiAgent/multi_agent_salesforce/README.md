# Unified Intelligent Chat - Salesforce Multi-Agent System

A ChatGPT-like interface with intelligent query routing for Salesforce development.

## 🎯 Overview

The Unified Intelligent Chat system provides a single, unified interface that automatically routes user queries to the appropriate handler without manual mode selection:

- **Salesforce Metadata**: Fetch and display org metadata (objects, fields, relationships)
- **Requirement Analysis**: Execute multi-agent pipeline (BA → Functional Consultant → Technical Architect)
- **Knowledge Base**: Query RAG system for documentation and guides
- **General Q&A**: Fallback LLM-based question answering

## ✨ Key Features

✅ **Single Unified Interface** - No mode switching required  
✅ **Intelligent Query Routing** - Automatic intent detection (< 100ms)  
✅ **Parallel Chat Sessions** - Work on multiple tasks simultaneously  
✅ **Persistent History** - Chat history survives application restarts (SQLite)  
✅ **Streaming Responses** - Real-time response display  
✅ **Source Attribution** - Know where information comes from  
✅ **Session Management** - Create, switch, and delete chat sessions  
✅ **Error Handling** - User-friendly messages with recovery actions  

## 🚀 Quick Start

### Running the Application

```bash
# Navigate to the project directory
cd MultiAgent/multi_agent_salesforce

# Run the unified chat
streamlit run ui/unified_chat_app.py
```

The application will open in your browser at `http://localhost:8501`

### First Time Setup

1. **Configure Salesforce Credentials** (optional for mock mode):
   - Click the ⚙️ Configuration section in the sidebar
   - Enter your Salesforce username, password, and security token
   - Click "Save Credentials"

2. **Create Your First Chat**:
   - Click "➕ New Chat" in the sidebar
   - Start asking questions!

## 💬 Example Queries

### Salesforce Org Queries
```
"List all custom objects in my org"
"Show me the fields for Account object"
"Describe the Contact object"
```

### Requirement Analysis
```
"Create a Lightning Web Component for account management"
"Build an Apex trigger for opportunity updates"
"Develop a Flow for lead conversion"
```

### Knowledge Base
```
"What is a Lightning Web Component?"
"How do I create a custom object?"
"Explain Salesforce validation rules"
```

### General Q&A
```
"Hello, how are you?"
"What can you help me with?"
```

## 🏗️ Architecture

```
chat/
├── models.py              # Data models (Message, ChatSession, IntentResult, HandlerResponse)
├── storage.py             # SQLite persistence (ChatHistoryStore)
├── session_manager.py     # Session management (ChatSessionManager)
├── router.py              # Intent classification and routing (QueryRouter)
├── handlers.py            # Intent handlers (Salesforce, Requirements, KB, General)
├── errors.py              # Error handling (ErrorResponse, handle_error)
├── interface.py           # Streamlit UI (ChatInterface)
├── config.py              # Configuration
├── app.py                 # Main application
└── test_integration.py    # Integration tests
```

## 🧪 Testing

Run the integration tests:

```bash
# From MultiAgent/multi_agent_salesforce directory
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

## ⚙️ Configuration

Edit `chat/config.py` to customize:

```python
# Database
DB_PATH = "data/chat_history.db"

# Session limits
MAX_SESSIONS_PER_ORG = 100
CONTEXT_WINDOW_SIZE = 20
SESSION_RETENTION_DAYS = 30

# Intent classification
INTENT_CONFIDENCE_THRESHOLD = 0.7

# Handler timeouts (seconds)
HANDLER_TIMEOUTS = {
    "salesforce_org": 5,
    "requirement_analysis": 60,
    "knowledge_base": 10,
    "general_qa": 10
}
```

## 🤖 Intent Classification

The system uses keyword-based classification with confidence scoring:

| Intent | Keywords | Threshold |
|--------|----------|-----------|
| **Salesforce Org** | "list objects", "show objects", "custom objects", "metadata", "describe", "fields" | 0.3 |
| **Requirement Analysis** | "create", "build", "develop", "LWC", "Apex", "Flow", "requirement" | 0.3 |
| **Knowledge Base** | "what is", "how to", "explain", "documentation", "guide", "tutorial" | 0.3 |
| **General Q&A** | Fallback for unmatched queries | 0.0 |

## 📊 Database Schema

### Sessions Table
```sql
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    metadata TEXT
);
```

### Messages Table
```sql
CREATE TABLE messages (
    message_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    metadata TEXT,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
);
```

## 🔧 Troubleshooting

### Database Issues
```bash
# Reset database
rm data/chat_history.db
python -c "from chat.app import initialize_database; initialize_database('data/chat_history.db')"
```

### Session Not Loading
```python
# Check sessions exist
from chat.storage import ChatHistoryStore
store = ChatHistoryStore()
sessions = store.load_sessions("your_org_id")
print(f"Found {len(sessions)} sessions")
store.close()
```

### Intent Classification Issues
```python
# Test classification
from chat.router import QueryRouter
router = QueryRouter(handlers={})
result = router.classify_intent("list all custom objects")
print(f"Intent: {result.intent}, Confidence: {result.confidence}")
```

## 📚 Documentation

- **User Guide**: `chat/README.md`
- **Implementation Summary**: `chat/IMPLEMENTATION_SUMMARY.md`
- **How to Run**: `HOW_TO_RUN.md`

## 🎨 UI Features

### Sidebar
- **New Chat Button**: Create new conversation
- **Session List**: View and switch between chats
- **Delete Button**: Remove unwanted chats (with confirmation)
- **Configuration Panel**: Set Salesforce credentials

### Chat Area
- **Message Display**: Clear distinction between user and assistant
- **Source Attribution**: Know where information comes from
- **Copy Button**: Copy assistant responses
- **Regenerate Button**: Regenerate last response
- **Streaming Support**: Real-time response display

## 🔐 Security

- **Credentials**: Stored in Streamlit session state (not persisted)
- **Database**: SQLite with ACID guarantees
- **Session Isolation**: Each org has independent sessions
- **Automatic Cleanup**: 30-day retention policy

## 📈 Performance

- ✅ Intent classification: < 100ms
- ✅ Session switching: < 500ms
- ✅ Message persistence: < 2 seconds
- ✅ Context window: 20 messages
- ✅ Database queries: Indexed for speed

## 🛠️ Development

### Project Structure
```
MultiAgent/multi_agent_salesforce/
├── chat/                  # Unified chat system
├── agents/                # Multi-agent components
├── core/                  # Pipeline and execution
├── knowledge_base/        # RAG system
├── session/               # Session management
├── shared_tools/          # Shared utilities
├── ui/                    # UI components
└── data/                  # Database and logs
```

### Adding New Intent Handlers

1. Create handler class in `chat/handlers.py`:
```python
class MyCustomHandler:
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        # Your logic here
        return HandlerResponse(
            content="Response text",
            source="Source: My Custom Handler",
            metadata={}
        )
```

2. Register in `chat/router.py`:
```python
INTENT_PATTERNS = {
    "my_custom_intent": {
        "keywords": ["custom", "special"],
        "confidence_threshold": 0.5
    }
}
```

3. Wire in `chat/app.py`:
```python
handlers = {
    "my_custom_intent": MyCustomHandler(),
    # ... other handlers
}
```

## 📝 License

Part of the Multi-Agent Salesforce System.

## 🤝 Contributing

This system is built with:
- **Python 3.8+**
- **Streamlit** for UI
- **SQLite** for persistence
- **Existing agents** (RAGAgent, MultiAgentPipeline)

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the documentation in `chat/README.md`
3. Run integration tests to verify system health

---

**Status**: ✅ Production Ready  
**Version**: 1.0  
**Last Updated**: 2025-01-XX
