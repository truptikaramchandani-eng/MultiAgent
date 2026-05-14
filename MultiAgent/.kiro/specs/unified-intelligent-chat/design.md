# Design Document: Unified Intelligent Chat

## Overview

The Unified Intelligent Chat system transforms the current multi-mode Streamlit UI into a single, ChatGPT-like interface that intelligently routes user queries to appropriate handlers while managing parallel chat sessions and persistent history. The system eliminates manual mode selection by automatically detecting user intent through semantic analysis and keyword matching, routing queries to Salesforce metadata handlers, requirement analysis pipelines, RAG knowledge base, or general Q&A handlers.

**Key Design Principles:**
- **Single Interface**: One unified chat input replaces multiple mode tabs
- **Intelligent Routing**: Automatic intent detection eliminates manual mode selection
- **Session Independence**: Each chat maintains isolated context and history
- **Persistence First**: All conversations survive application restarts
- **Streaming UX**: Progressive response display with real-time feedback

**Technology Stack:**
- **UI Framework**: Streamlit (existing)
- **Storage**: SQLite for chat history persistence
- **Session Management**: In-memory with disk backup
- **Intent Classification**: Keyword-based with semantic fallback
- **LLM Integration**: Existing `llm_client` (Ollama/Gemini)

## Architecture

### High-Level Architecture

```mermaid
graph TB
    UI[Chat Interface<br/>Streamlit UI]
    Router[Query Router<br/>Intent Classifier]
    SessionMgr[Session Manager<br/>UUID-based Sessions]
    Store[Chat History Store<br/>SQLite Database]
    
    SF[Salesforce Metadata<br/>Handler]
    REQ[Requirement Analysis<br/>Handler]
    KB[Knowledge Base<br/>Handler]
    QA[General Q&A<br/>Handler]
    
    UI -->|User Query| Router
    Router -->|Intent: salesforce_org| SF
    Router -->|Intent: requirement_analysis| REQ
    Router -->|Intent: knowledge_base| KB
    Router -->|Intent: general_qa| QA
    
    UI <-->|Manage Sessions| SessionMgr
    SessionMgr <-->|Persist/Load| Store
    
    SF -->|Response| UI
    REQ -->|Response| UI
    KB -->|Response| UI
    QA -->|Response| UI
    
    style UI fill:#e1f5ff
    style Router fill:#fff4e1
    style SessionMgr fill:#f0e1ff
    style Store fill:#e1ffe1
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant User
    participant UI as Chat Interface
    participant SM as Session Manager
    participant Router as Query Router
    participant Handler as Intent Handler
    participant Store as Chat History Store
    
    User->>UI: Enter query
    UI->>SM: Get current session
    SM-->>UI: Session context
    UI->>Router: Classify intent(query)
    Router-->>UI: Intent + confidence
    UI->>Handler: Process query
    Handler-->>UI: Response (streaming)
    UI->>SM: Add message to session
    SM->>Store: Persist message
    Store-->>SM: Confirmation
    UI->>User: Display response
```

## Components and Interfaces

### 1. Chat Interface Component

**Responsibility**: Unified UI for all chat interactions

**Key Features:**
- Single text input area (bottom of screen)
- Sidebar with session list and "New Chat" button
- Message display with user/assistant distinction
- Streaming response display with typing indicator
- Message action buttons (Copy, Regenerate)
- Session deletion with confirmation

**Interface:**
```python
class ChatInterface:
    """Streamlit-based unified chat interface.
    
    **Validates: Requirements 1.1-1.6, 10.1-10.4, 11.1-11.5**
    """
    
    def render(self) -> None:
        """Render the complete chat interface."""
        
    def render_sidebar(self) -> None:
        """Render session list and controls."""
        
    def render_chat_area(self, session: ChatSession) -> None:
        """Render messages for current session."""
        
    def handle_user_input(self, query: str) -> None:
        """Process user query through routing pipeline."""
        
    def stream_response(self, response_generator) -> None:
        """Display streaming response with typing indicator."""
```

**State Management:**
```python
# Streamlit session state keys
st.session_state.current_session_id: str  # Active session UUID
st.session_state.sessions: Dict[str, ChatSession]  # All loaded sessions
st.session_state.streaming: bool  # Response streaming flag
```

### 2. Query Router Component

**Responsibility**: Classify user intent and route to appropriate handler

**Classification Strategy:**
1. **Keyword Matching**: Fast pattern matching for common intents
2. **Semantic Analysis**: Embedding-based similarity for ambiguous cases
3. **Confidence Scoring**: Threshold-based routing decisions

**Intent Categories:**
- `salesforce_org`: Metadata queries (objects, fields, relationships)
- `requirement_analysis`: Development requests (LWC, Apex, Flow)
- `knowledge_base`: Documentation and how-to questions
- `general_qa`: Fallback for unmatched queries

**Interface:**
```python
class QueryRouter:
    """Intent classification and query routing.
    
    **Validates: Requirements 5.1-5.5, 6.1-6.5, 7.1-7.5, 8.1-8.4, 9.1-9.4**
    """
    
    def classify_intent(self, query: str, context: List[Message]) -> IntentResult:
        """Classify user query intent.
        
        Args:
            query: User input text
            context: Recent message history for context
            
        Returns:
            IntentResult with intent type, confidence, and metadata
        """
        
    def route_query(self, query: str, intent: IntentResult) -> HandlerResponse:
        """Route query to appropriate handler.
        
        Args:
            query: User input text
            intent: Classification result
            
        Returns:
            Handler response with answer and metadata
        """
```

**Intent Classification Rules:**
```python
INTENT_PATTERNS = {
    "salesforce_org": {
        "keywords": ["list objects", "show objects", "custom objects", 
                    "standard objects", "org metadata", "describe", "fields"],
        "confidence_threshold": 0.8
    },
    "requirement_analysis": {
        "keywords": ["create", "build", "develop", "Lightning Web Component",
                    "LWC", "Apex", "Flow", "requirement", "implement"],
        "confidence_threshold": 0.7
    },
    "knowledge_base": {
        "keywords": ["what is", "how to", "explain", "documentation", 
                    "guide", "tutorial", "best practice"],
        "confidence_threshold": 0.6
    },
    "general_qa": {
        "keywords": [],  # Fallback - no specific patterns
        "confidence_threshold": 0.0
    }
}
```

### 3. Session Manager Component

**Responsibility**: Manage parallel chat sessions with independent context

**Key Features:**
- UUID-based session identification
- Independent message history per session
- Automatic title generation from first message
- Session switching without termination
- Context window management (20 message limit)

**Interface:**
```python
class SessionManager:
    """Manage multiple parallel chat sessions.
    
    **Validates: Requirements 2.1-2.5, 4.1-4.4, 14.1-14.4**
    """
    
    def create_session(self, org_id: str) -> ChatSession:
        """Create new chat session with unique UUID."""
        
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """Retrieve session by ID."""
        
    def add_message(self, session_id: str, message: Message) -> None:
        """Add message to session history."""
        
    def generate_title(self, session_id: str) -> str:
        """Generate descriptive title from first message."""
        
    def delete_session(self, session_id: str) -> bool:
        """Delete session from memory and storage."""
        
    def get_context(self, session_id: str, max_messages: int = 20) -> List[Message]:
        """Get recent messages for context window."""
```

### 4. Chat History Store Component

**Responsibility**: Persistent storage for chat sessions and messages

**Storage Strategy:**
- **Database**: SQLite for structured queries and ACID guarantees
- **Schema**: Normalized tables for sessions and messages
- **Indexing**: Session ID and timestamp indexes for fast retrieval
- **Retention**: 30-day automatic cleanup

**Interface:**
```python
class ChatHistoryStore:
    """Persistent storage for chat history using SQLite.
    
    **Validates: Requirements 3.1-3.5, 12.3-12.4**
    """
    
    def __init__(self, db_path: str = "chat_history.db"):
        """Initialize SQLite connection and create schema."""
        
    def save_session(self, session: ChatSession) -> None:
        """Persist session metadata to database."""
        
    def save_message(self, session_id: str, message: Message) -> None:
        """Persist message to database (within 2 seconds)."""
        
    def load_sessions(self, org_id: str) -> List[ChatSession]:
        """Load all sessions for organization."""
        
    def load_messages(self, session_id: str) -> List[Message]:
        """Load all messages for session."""
        
    def delete_session(self, session_id: str) -> None:
        """Delete session and all associated messages."""
        
    def cleanup_old_sessions(self, days: int = 30) -> int:
        """Delete sessions older than specified days."""
```

### 5. Intent Handlers

#### Salesforce Metadata Handler

**Responsibility**: Fetch and format Salesforce org metadata

**Interface:**
```python
class SalesforceMetadataHandler:
    """Handle Salesforce org metadata queries.
    
    **Validates: Requirements 5.1-5.5**
    """
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process Salesforce metadata query.
        
        Returns:
            HandlerResponse with formatted metadata and source attribution
        """
```

#### Requirement Analysis Handler

**Responsibility**: Execute multi-agent pipeline for requirement analysis

**Interface:**
```python
class RequirementAnalysisHandler:
    """Handle requirement analysis queries.
    
    **Validates: Requirements 6.1-6.5**
    """
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process requirement analysis query.
        
        Returns:
            HandlerResponse with BA → FC → TA pipeline results
        """
```

#### Knowledge Base Handler

**Responsibility**: Query RAG system for knowledge base answers

**Interface:**
```python
class KnowledgeBaseHandler:
    """Handle knowledge base queries using RAG.
    
    **Validates: Requirements 7.1-7.5**
    """
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process knowledge base query.
        
        Returns:
            HandlerResponse with RAG answer, sources, and confidence
        """
```

#### General Q&A Handler

**Responsibility**: Fallback handler for general questions

**Interface:**
```python
class GeneralQAHandler:
    """Handle general Q&A queries using LLM.
    
    **Validates: Requirements 8.1-8.4**
    """
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process general Q&A query.
        
        Returns:
            HandlerResponse with LLM-generated answer
        """
```

## Data Models

### ChatSession Model

```python
@dataclass
class ChatSession:
    """Represents an independent chat conversation.
    
    **Validates: Requirements 2.1-2.5, 3.1-3.5**
    """
    session_id: str  # UUID v4
    org_id: str  # Organization identifier
    title: str  # Display title (max 50 chars)
    created_at: datetime
    updated_at: datetime
    messages: List[Message]  # Message history
    metadata: Dict[str, Any]  # Additional session data
    
    def add_message(self, message: Message) -> None:
        """Add message and update timestamp."""
        
    def get_context(self, max_messages: int = 20) -> List[Message]:
        """Get recent messages for context window."""
```

### Message Model

```python
@dataclass
class Message:
    """Represents a single chat message.
    
    **Validates: Requirements 3.2, 11.1-11.5**
    """
    message_id: str  # UUID v4
    session_id: str  # Parent session
    role: str  # "user" or "assistant"
    content: str  # Message text
    timestamp: datetime
    metadata: Dict[str, Any]  # Intent, sources, confidence, etc.
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for storage."""
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Deserialize from dictionary."""
```

### IntentResult Model

```python
@dataclass
class IntentResult:
    """Result of intent classification.
    
    **Validates: Requirements 9.1-9.4**
    """
    intent: str  # Intent category
    confidence: float  # 0.0 to 1.0
    keywords_matched: List[str]  # Matched keywords
    processing_time_ms: float  # Classification latency
    
    def should_log_for_review(self) -> bool:
        """Check if confidence is below threshold (0.7)."""
```

### HandlerResponse Model

```python
@dataclass
class HandlerResponse:
    """Response from intent handler.
    
    **Validates: Requirements 13.1-13.5, 15.1-15.5**
    """
    content: str  # Response text
    source: str  # Source attribution
    metadata: Dict[str, Any]  # Handler-specific data
    error: Optional[str] = None  # Error message if failed
    
    def format_for_display(self) -> str:
        """Format response with source attribution."""
```

### Database Schema

```sql
-- Sessions table
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    metadata TEXT,  -- JSON
    INDEX idx_org_id (org_id),
    INDEX idx_updated_at (updated_at)
);

-- Messages table
CREATE TABLE messages (
    message_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    metadata TEXT,  -- JSON
    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
    INDEX idx_session_id (session_id),
    INDEX idx_timestamp (timestamp)
);
```

## Error Handling

### Error Categories

1. **Connection Errors**: Salesforce connection failures
2. **Handler Errors**: Processing failures in intent handlers
3. **Storage Errors**: Database write/read failures
4. **Timeout Errors**: Handler processing exceeds time limits

### Error Response Format

```python
@dataclass
class ErrorResponse:
    """Standardized error response.
    
    **Validates: Requirements 13.1-13.5**
    """
    error_type: str  # Category of error
    message: str  # User-friendly explanation
    suggested_actions: List[str]  # Actionable next steps
    technical_details: Optional[str]  # Debug information
    timestamp: datetime
    session_id: str
```

### Error Handling Strategy

```python
def handle_error(error: Exception, context: Dict[str, Any]) -> ErrorResponse:
    """Convert exception to user-friendly error response.
    
    **Validates: Requirements 13.1-13.5**
    """
    error_mapping = {
        SalesforceConnectionError: {
            "type": "connection_error",
            "message": "Unable to connect to Salesforce org",
            "actions": [
                "Check your Salesforce credentials",
                "Verify security token is correct",
                "Click 'Reconnect' to try again"
            ]
        },
        HandlerTimeoutError: {
            "type": "timeout_error",
            "message": "Request took too long to process",
            "actions": [
                "Try rephrasing your question",
                "Break complex requests into smaller parts"
            ]
        },
        StorageError: {
            "type": "storage_error",
            "message": "Failed to save chat history",
            "actions": [
                "Your message was processed but not saved",
                "Check disk space and permissions"
            ]
        }
    }
    # Map exception to error response...
```

## Testing Strategy

This feature combines UI components, infrastructure (session management, persistence), and query routing logic. The testing strategy reflects this mix:

### Unit Testing

**Focus Areas:**
- **Intent Classification**: Test keyword matching and confidence scoring with specific examples
- **Session Management**: Test session creation, message addition, context window management
- **Data Serialization**: Test Message and ChatSession serialization/deserialization
- **Error Handling**: Test error response formatting and suggested actions

**Example Tests:**
```python
def test_intent_classification_salesforce_org():
    """Test Salesforce org intent detection."""
    router = QueryRouter()
    result = router.classify_intent("list all custom objects")
    assert result.intent == "salesforce_org"
    assert result.confidence >= 0.8

def test_session_context_window():
    """Test context window limits to 20 messages."""
    session = ChatSession(session_id="test", org_id="org1", title="Test")
    for i in range(25):
        session.add_message(Message(role="user", content=f"Message {i}"))
    context = session.get_context(max_messages=20)
    assert len(context) == 20
    assert context[0].content == "Message 5"  # Oldest in window

def test_message_serialization_round_trip():
    """Test message serialization preserves data."""
    original = Message(
        message_id="123",
        session_id="456",
        role="user",
        content="Test message",
        timestamp=datetime.now(),
        metadata={"intent": "test"}
    )
    serialized = original.to_dict()
    deserialized = Message.from_dict(serialized)
    assert deserialized.message_id == original.message_id
    assert deserialized.content == original.content
```

### Integration Testing

**Focus Areas:**
- **End-to-End Query Flow**: User input → routing → handler → response
- **Database Persistence**: Session and message CRUD operations
- **Handler Integration**: Each handler with its backend (Salesforce API, RAG, LLM)
- **Session Switching**: Load different sessions and verify context isolation

**Example Tests:**
```python
def test_end_to_end_knowledge_base_query():
    """Test complete flow for knowledge base query."""
    interface = ChatInterface()
    session_id = interface.create_new_session("org1")
    response = interface.handle_user_input("What is a Lightning Web Component?")
    
    assert response.source == "Source: RAG Knowledge Base"
    assert "Lightning Web Component" in response.content
    
    # Verify persistence
    store = ChatHistoryStore()
    messages = store.load_messages(session_id)
    assert len(messages) == 2  # User + assistant

def test_session_persistence_across_restarts():
    """Test sessions survive application restart."""
    # Create session and add messages
    manager = SessionManager()
    session = manager.create_session("org1")
    manager.add_message(session.session_id, Message(role="user", content="Test"))
    
    # Simulate restart
    manager = SessionManager()  # New instance
    loaded_sessions = manager.load_all_sessions("org1")
    
    assert len(loaded_sessions) == 1
    assert loaded_sessions[0].session_id == session.session_id
```

### UI Testing

**Focus Areas:**
- **Streamlit Component Rendering**: Verify UI elements display correctly
- **User Interactions**: Test button clicks, input submission, session switching
- **Streaming Display**: Verify progressive response rendering

**Testing Approach:**
- Use Streamlit's testing utilities for component verification
- Manual testing for UX validation (streaming, animations, responsiveness)
- Screenshot comparison for visual regression

### Performance Testing

**Focus Areas:**
- **Intent Classification Latency**: Must complete within 100ms
- **Session Switching**: Must load within 500ms
- **Message Persistence**: Must save within 2 seconds
- **Concurrent Sessions**: Support 10+ parallel sessions

**Example Tests:**
```python
def test_intent_classification_performance():
    """Test classification completes within 100ms."""
    router = QueryRouter()
    start = time.time()
    result = router.classify_intent("list all custom objects")
    elapsed_ms = (time.time() - start) * 1000
    assert elapsed_ms < 100

def test_session_switching_performance():
    """Test session switching completes within 500ms."""
    manager = SessionManager()
    # Create 10 sessions with history
    session_ids = [manager.create_session("org1").session_id for _ in range(10)]
    
    start = time.time()
    session = manager.get_session(session_ids[5])
    elapsed_ms = (time.time() - start) * 1000
    assert elapsed_ms < 500
```

### Why Property-Based Testing Is Not Applicable

Property-based testing (PBT) is **not appropriate** for this feature because:

1. **UI Components**: The chat interface is primarily UI rendering and user interaction, which cannot be validated through universal properties
2. **Infrastructure Configuration**: Session management and persistence are configuration and state management, not pure functions with universal properties
3. **External Service Integration**: Handlers interact with external services (Salesforce API, RAG system) where behavior is deterministic per service, not varying meaningfully with input structure
4. **Intent Classification**: While classification logic exists, it's based on keyword matching and thresholds, better tested with specific examples than random inputs

**Alternative Testing Strategies:**
- **Snapshot Testing**: For UI component rendering
- **Example-Based Unit Tests**: For intent classification with representative queries
- **Integration Tests**: For end-to-end flows with real backends
- **Mock-Based Tests**: For handler logic isolated from external services

## Implementation Notes

### Migration from Current UI

**Current State:**
- Multi-mode UI with tabs: "RAG Q&A", "Requirement Analysis", "System Status"
- Mode selection via radio buttons
- Separate interfaces for each mode

**Migration Strategy:**
1. **Phase 1**: Implement new components alongside existing UI
   - Create `ChatInterface`, `QueryRouter`, `SessionManager`, `ChatHistoryStore`
   - Add new route `/unified-chat` to test in parallel
2. **Phase 2**: Integrate handlers with existing agents
   - Wrap existing `RAGAgent`, `MultiAgentPipeline` in handler interfaces
   - Preserve existing functionality while adding routing layer
3. **Phase 3**: Switch default UI and deprecate old modes
   - Make `/unified-chat` the default landing page
   - Keep old UI accessible via `/legacy` for transition period
4. **Phase 4**: Remove legacy UI after validation period

### Performance Considerations

**Intent Classification Optimization:**
- Cache keyword patterns in memory for fast matching
- Use trie data structure for efficient keyword lookup
- Fallback to semantic analysis only when confidence < 0.7

**Session Loading Optimization:**
- Lazy load message history (load on demand, not on session list)
- Index database on `session_id` and `timestamp` for fast queries
- Limit initial load to 20 most recent messages per session

**Streaming Response Optimization:**
- Use Streamlit's `st.write_stream()` for efficient token streaming
- Buffer tokens in 50-token chunks to reduce UI updates
- Display typing indicator immediately while waiting for first token

### Security Considerations

**Input Validation:**
- Sanitize user input before database insertion (prevent SQL injection)
- Limit message content length (10,000 characters max)
- Validate session IDs are valid UUIDs before queries

**Data Privacy:**
- Store chat history per organization (org_id isolation)
- Implement session cleanup after 30 days
- Do not log sensitive information (passwords, tokens) in error messages

**Access Control:**
- Verify user has access to organization before loading sessions
- Implement session ownership validation
- Prevent cross-organization session access

## Deployment Considerations

**Database Initialization:**
```python
def initialize_database():
    """Create database schema on first run."""
    store = ChatHistoryStore()
    store.create_schema()
    store.create_indexes()
```

**Configuration:**
```python
# config.py
CHAT_CONFIG = {
    "db_path": "data/chat_history.db",
    "max_sessions_per_org": 100,
    "max_messages_per_session": 1000,
    "context_window_size": 20,
    "session_retention_days": 30,
    "intent_confidence_threshold": 0.7,
    "classification_timeout_ms": 100
}
```

**Monitoring:**
- Log intent classification confidence for queries below threshold
- Track handler response times and error rates
- Monitor database size and implement cleanup alerts
- Track session creation and deletion rates

## Future Enhancements

1. **Advanced Intent Classification**: Use fine-tuned LLM for semantic intent detection
2. **Multi-Modal Support**: Handle image uploads and file attachments
3. **Conversation Branching**: Allow users to fork conversations at any message
4. **Search Across Sessions**: Full-text search across all chat history
5. **Export Conversations**: Download chat history as PDF or Markdown
6. **Collaborative Sessions**: Share sessions with team members
7. **Voice Input**: Speech-to-text for hands-free interaction
8. **Custom Handlers**: Allow users to register custom intent handlers

---

**Document Version**: 1.0  
**Last Updated**: 2025-01-XX  
**Status**: Ready for Review
