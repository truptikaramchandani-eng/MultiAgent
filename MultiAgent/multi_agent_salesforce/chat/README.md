# Unified Intelligent Chat

A ChatGPT-like interface with intelligent query routing for Salesforce development.

## Overview

The Unified Intelligent Chat system provides a single, unified interface that automatically routes user queries to the appropriate handler:

- **Salesforce Metadata**: Fetch and display org metadata (objects, fields, relationships)
- **Requirement Analysis**: Execute multi-agent pipeline (BA → FC → TA)
- **Knowledge Base**: Query RAG system for documentation and guides
- **General Q&A**: Fallback LLM-based question answering

## Features

✅ **Single Unified Interface** - No mode switching required  
✅ **Intelligent Query Routing** - Automatic intent detection  
✅ **Parallel Chat Sessions** - Work on multiple tasks simultaneously  
✅ **Persistent History** - Chat history survives application restarts  
✅ **Streaming Responses** - Real-time response display  
✅ **Source Attribution** - Know where information comes from  
✅ **Session Management** - Create, switch, and delete chat sessions  

## Architecture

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
└── README.md              # This file
```

## Usage

### Running the Unified Chat

```python
# From MultiAgent/multi_agent_salesforce directory
streamlit run ui/unified_chat_app.py
```

### Programmatic Usage

```python
from chat.app import create_app

# Create app instance
app = create_app(org_id="my_org", sf_mode="mock")

# Render UI
app.render()
```

### Creating a New Session

```python
from chat.storage import ChatHistoryStore
from chat.session_manager import ChatSessionManager

# Initialize components
storage = ChatHistoryStore(db_path="data/chat_history.db")
session_manager = ChatSessionManager(storage=storage)

# Create session
session = session_manager.create_session(org_id="my_org", title="New Chat")

# Add messages
session_manager.add_message(
    session_id=session.session_id,
    role="user",
    content="List all custom objects"
)
```

### Query Routing

```python
from chat.router import QueryRouter
from chat.handlers import (
    SalesforceMetadataHandler,
    KnowledgeBaseHandler,
    GeneralQAHandler
)

# Create handlers
handlers = {
    "salesforce_org": SalesforceMetadataHandler(),
    "knowledge_base": KnowledgeBaseHandler(),
    "general_qa": GeneralQAHandler()
}

# Create router
router = QueryRouter(handlers=handlers)

# Process query
response = router.process_query(
    query="What is a Lightning Web Component?",
    context={"org_id": "my_org"}
)

print(response.content)
print(f"Source: {response.source}")
```

## Configuration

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
CLASSIFICATION_TIMEOUT_MS = 100

# Handler timeouts (seconds)
HANDLER_TIMEOUTS = {
    "salesforce_org": 5,
    "requirement_analysis": 60,
    "knowledge_base": 10,
    "general_qa": 10
}
```

## Intent Classification

The system uses keyword-based classification with confidence scoring:

### Salesforce Org Queries
**Keywords**: "list objects", "show objects", "custom objects", "metadata", "describe", "fields"  
**Confidence Threshold**: 0.8

### Requirement Analysis
**Keywords**: "create", "build", "develop", "LWC", "Apex", "Flow", "requirement"  
**Confidence Threshold**: 0.7

### Knowledge Base
**Keywords**: "what is", "how to", "explain", "documentation", "guide", "tutorial"  
**Confidence Threshold**: 0.6

### General Q&A
**Fallback**: Any query that doesn't match above patterns  
**Confidence Threshold**: 0.0

## Database Schema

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

## Error Handling

The system provides user-friendly error messages with suggested actions:

```python
from chat.errors import handle_error, SalesforceConnectionError

try:
    # Some operation
    pass
except Exception as e:
    error_response = handle_error(e, {"session_id": "123"})
    print(error_response.format_for_display())
```

**Error Types**:
- `connection_error`: Salesforce connection failures
- `timeout_error`: Handler processing timeouts
- `storage_error`: Database failures
- `classification_error`: Intent classification failures
- `validation_error`: Invalid input
- `unknown_error`: Unexpected errors

## Testing

Run tests with pytest:

```bash
# Run all tests
pytest chat/

# Run specific test file
pytest chat/test_models.py

# Run with coverage
pytest --cov=chat chat/
```

## Migration from Legacy UI

The unified chat runs alongside the existing UI during the transition period:

1. **Access Unified Chat**: Navigate to `/unified-chat` route
2. **Access Legacy UI**: Navigate to `/rag-app` route (existing)
3. **Switch Between**: Use navigation links in sidebar

## Troubleshooting

### Database Issues
```bash
# Reset database
rm data/chat_history.db
python -c "from chat.app import initialize_database; initialize_database('data/chat_history.db')"
```

### Session Not Loading
```python
# Check session exists
from chat.storage import ChatHistoryStore
store = ChatHistoryStore()
sessions = store.load_sessions("my_org")
print(f"Found {len(sessions)} sessions")
```

### Intent Classification Issues
```python
# Test classification
from chat.router import QueryRouter
router = QueryRouter(handlers={})
result = router.classify_intent("list all custom objects")
print(f"Intent: {result.intent}, Confidence: {result.confidence}")
```

## Requirements Validation

This implementation validates the following requirements:

- ✅ **1.1-1.6**: Unified chat interface
- ✅ **2.1-2.5**: Parallel session management
- ✅ **3.1-3.5**: Chat history persistence
- ✅ **4.1-4.4**: Automatic title generation
- ✅ **5.1-5.5**: Salesforce org query routing
- ✅ **6.1-6.5**: Requirement analysis routing
- ✅ **7.1-7.5**: Knowledge base routing
- ✅ **8.1-8.4**: General Q&A routing
- ✅ **9.1-9.4**: Intent classification accuracy
- ✅ **10.1-10.4**: Streaming response display
- ✅ **11.1-11.5**: Message action controls
- ✅ **12.1-12.5**: Session deletion
- ✅ **13.1-13.5**: Error handling
- ✅ **14.1-14.4**: Context preservation
- ✅ **15.1-15.5**: Source attribution

## License

Part of the Multi-Agent Salesforce System.
