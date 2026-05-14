# Design Document: Multi-Org RAG Parallel Multi-Agent System

## Overview

This design document specifies the technical architecture for enhancing the existing sequential single-org Salesforce multi-agent system into a Multi-Org, RAG-based, Parallel Multi-Agent System. The enhanced system introduces parallel execution capabilities, multi-organization support, retrieval-augmented generation for knowledge-based queries, conversation memory management, and an ERP-grade user interface.

### System Goals

- **Multi-Org Support**: Connect and manage multiple Salesforce organizations simultaneously with complete data isolation
- **Parallel Execution**: Support concurrent agent sessions using async I/O patterns
- **Knowledge Retrieval**: Implement RAG pipeline for context-aware responses using PDF documentation and org metadata
- **Conversation Memory**: Maintain persistent session history for multi-turn conversations
- **Guardrails**: Enforce Salesforce-only domain constraints on all queries and responses
- **Real-Time Visibility**: Provide live execution status updates through ERP-grade UI
- **Scalability**: Handle at least 10 concurrent sessions with sub-5-second response times

### Key Design Principles

1. **Modularity**: New components integrate cleanly with existing agent pipeline
2. **Async-First**: All I/O operations use asyncio for non-blocking execution
3. **Isolation**: Sessions, orgs, and memory stores maintain strict boundaries
4. **Performance**: Caching, connection pooling, and batch operations optimize throughput
5. **Reliability**: Comprehensive error handling and graceful degradation

## Architecture

### High-Level System Architecture

```mermaid
graph TB
    subgraph "UI Layer"
        UI[ERP-Grade UI<br/>Streamlit/React]
        UI_Sidebar[Left Sidebar<br/>Navigation]
        UI_Main[Main Area<br/>Split View]
        UI_Right[Right Sidebar<br/>Status]
    end
    
    subgraph "Orchestration Layer"
        Orchestrator[Orchestrator<br/>Async Task Manager]
        SessionMgr[Session Manager<br/>Multi-Session Control]
        MemoryMgr[Memory Manager<br/>Conversation History]
        Guardrails[Guardrail Engine<br/>Salesforce-Only Filter]
    end
    
    subgraph "Agent Layer"
        Pipeline[Pipeline Agent<br/>Req→Scope→Sol]
        RAGAgent[RAG Agent<br/>Q&A + Context]
    end
    
    subgraph "Data Layer"
        MultiOrg[Multi-Org Connector<br/>SF Auth & Metadata]
        RAGEngine[RAG Engine<br/>Retrieval System]
        VectorDB[(Vector DB<br/>ChromaDB)]
        MemoryStore[(Memory Store<br/>JSON Files)]
    end
    
    subgraph "External"
        SF[Salesforce Orgs<br/>Multiple Instances]
        PDFs[PDF Documents<br/>Knowledge Base]
    end
    
    UI --> Orchestrator
    Orchestrator --> SessionMgr
    Orchestrator --> Guardrails
    SessionMgr --> MemoryMgr
    Orchestrator --> Pipeline
    Orchestrator --> RAGAgent
    Pipeline --> MultiOrg
    RAGAgent --> RAGEngine
    RAGEngine --> VectorDB
    MemoryMgr --> MemoryStore
    MultiOrg --> SF
    RAGEngine --> PDFs
```

### Component Interaction Flow

**Pipeline Agent Flow (Requirement Analysis)**:
```
User Request → Orchestrator → Guardrails (validate) → Session Manager (get session) 
→ Memory Manager (load history) → Pipeline Agent → Multi-Org Connector (fetch metadata) 
→ RAG Engine (get best practices) → Pipeline Execution (Req→Scope→Sol) 
→ Memory Manager (save) → UI (display with progress)
```

**RAG Agent Flow (Q&A)**:
```
User Query → Orchestrator → Guardrails (validate) → Session Manager (get session) 
→ Memory Manager (load history) → RAG Agent → RAG Engine (retrieve context) 
→ Vector DB (similarity search) → LLM (generate response) 
→ Memory Manager (save) → UI (display)
```

## Components and Interfaces

### 1. Orchestrator (`core/orchestrator.py`)

**Purpose**: Central async task coordinator managing parallel agent execution

**Responsibilities**:
- Route requests to appropriate agents (Pipeline vs RAG)
- Manage async task lifecycle (create, monitor, cancel)
- Implement timeout handling (60s default)
- Maintain task queue (max 100 pending)
- Coordinate with Session Manager and Memory Manager

**Key Methods**:
```python
class Orchestrator:
    async def execute_pipeline(
        self, 
        session_id: str, 
        requirement_text: str, 
        org_id: str,
        progress_callback: Callable
    ) -> dict
    
    async def execute_rag_query(
        self, 
        session_id: str, 
        query: str, 
        org_id: str | None
    ) -> dict
    
    async def cancel_task(self, task_id: str) -> bool
    
    def get_active_tasks(self) -> list[dict]
```

**Design Decisions**:
- Uses `asyncio.create_task()` for non-blocking execution
- Implements `asyncio.Queue` for request buffering
- Uses `asyncio.wait_for()` for timeout enforcement
- Maintains task registry with `{task_id: Task}` mapping

### 2. Session Manager (`core/session_manager.py`)

**Purpose**: Manage multiple concurrent chat sessions

**Responsibilities**:
- Create unique session identifiers (UUID4)
- Track active sessions with metadata
- Route requests to correct session context
- Implement session timeout (30 min inactivity)
- Coordinate session cleanup

**Key Methods**:
```python
class SessionManager:
    def create_session(self, session_type: str) -> str  # Returns session_id
    
    def get_session(self, session_id: str) -> Session | None
    
    def list_sessions(self, active_only: bool = True) -> list[Session]
    
    def close_session(self, session_id: str) -> bool
    
    def cleanup_expired_sessions(self) -> int  # Returns count cleaned
```

**Session Data Model**:
```python
@dataclass
class Session:
    session_id: str
    session_type: str  # "pipeline" | "rag"
    org_id: str | None
    created_at: datetime
    last_activity: datetime
    metadata: dict
```

### 3. Memory Manager (`core/memory_manager.py`)

**Purpose**: Persist and retrieve conversation history

**Responsibilities**:
- Store messages with timestamps and session context
- Retrieve conversation history for context
- Implement semantic search over history
- Persist to JSON files atomically
- Implement automatic cleanup (90 days)

**Key Methods**:
```python
class MemoryManager:
    async def store_message(
        self, 
        session_id: str, 
        role: str,  # "user" | "assistant" | "system"
        content: str,
        metadata: dict | None = None
    ) -> None
    
    async def get_history(
        self, 
        session_id: str, 
        limit: int = 10
    ) -> list[Message]
    
    async def search_history(
        self, 
        session_id: str, 
        query: str, 
        limit: int = 5
    ) -> list[Message]
    
    async def summarize_history(
        self, 
        session_id: str, 
        max_tokens: int = 5000
    ) -> str
```

**Message Data Model**:
```python
@dataclass
class Message:
    message_id: str
    session_id: str
    role: str
    content: str
    timestamp: datetime
    metadata: dict
```

**Storage Format** (`memory/sessions/{session_id}.json`):
```json
{
  "session_id": "uuid",
  "created_at": "ISO8601",
  "messages": [
    {
      "message_id": "uuid",
      "role": "user",
      "content": "text",
      "timestamp": "ISO8601",
      "metadata": {}
    }
  ]
}
```

### 4. Guardrail Engine (`core/guardrails.py`)

**Purpose**: Enforce Salesforce-only domain constraints

**Responsibilities**:
- Classify queries as Salesforce-related or not
- Reject non-Salesforce queries with informative messages
- Validate agent responses for domain compliance
- Log guardrail violations

**Key Methods**:
```python
class GuardrailEngine:
    async def validate_query(self, query: str) -> GuardrailResult
    
    async def validate_response(self, response: str) -> GuardrailResult
    
    def get_rejection_message(self) -> str
```

**Classification Logic**:
- **Accept**: Apex, LWC, Flows, Salesforce Clouds, Salesforce objects, SOQL, Salesforce configuration
- **Reject**: Java backend, generic programming, non-Salesforce databases, non-Salesforce frameworks

**Implementation Approach**:
- Use keyword matching with weighted scoring
- Leverage existing `classify_requirement_technology()` from requirement_agent
- Add LLM-based classification as fallback for ambiguous cases

### 5. Multi-Org Connector (`multi_org/connector.py`)

**Purpose**: Manage connections to multiple Salesforce organizations

**Responsibilities**:
- Authenticate with username/password/security token
- Maintain connection pool (up to 5 orgs)
- Fetch and cache metadata per org
- Tag all data with source org identifier
- Handle connection failures gracefully

**Key Methods**:
```python
class MultiOrgConnector:
    async def connect_org(
        self, 
        org_id: str, 
        username: str, 
        password: str, 
        security_token: str
    ) -> bool
    
    async def disconnect_org(self, org_id: str) -> bool
    
    async def fetch_metadata(self, org_id: str) -> dict
    
    def get_connected_orgs(self) -> list[OrgInfo]
    
    async def test_connection(self, org_id: str) -> bool
```

**Org Data Model**:
```python
@dataclass
class OrgInfo:
    org_id: str
    org_name: str
    username: str
    connected_at: datetime
    last_sync: datetime
    metadata_cache: dict
```

**Metadata Caching Strategy**:
- Cache metadata in memory with TTL (1 hour)
- Persist cache to disk (`multi_org/cache/{org_id}.json`)
- Implement incremental refresh for changed objects
- Use ETag/Last-Modified headers when available

**Security**:
- Encrypt credentials at rest using AES-256
- Store encrypted credentials in `multi_org/credentials.enc`
- Never log passwords or tokens in plain text

### 6. RAG Engine (`knowledge_base/retriever/retriever.py`)

**Purpose**: Implement retrieval-augmented generation pipeline

**Responsibilities**:
- Generate query embeddings
- Perform similarity search in Vector DB
- Rank and filter results by relevance
- Filter by org identifier when specified
- Return top-k chunks with metadata

**Key Methods**:
```python
class RAGEngine:
    async def retrieve(
        self, 
        query: str, 
        org_id: str | None = None, 
        top_k: int = 5,
        similarity_threshold: float = 0.7
    ) -> list[RetrievalResult]
    
    async def embed_query(self, query: str) -> list[float]
    
    def format_context(self, results: list[RetrievalResult]) -> str
```

**Retrieval Result Model**:
```python
@dataclass
class RetrievalResult:
    chunk_id: str
    content: str
    similarity_score: float
    metadata: dict  # source_file, page_number, org_id
```

**Retrieval Strategy**:
1. Generate query embedding using sentence transformer
2. Query Vector DB with cosine similarity
3. Filter by org_id if specified
4. Apply similarity threshold (0.7 default)
5. Return top-k results (5 default)
6. Format as context string for LLM prompt

### 7. Knowledge Base Ingestion (`knowledge_base/ingestion/ingest_pipeline.py`)

**Purpose**: Process PDFs and metadata into vector embeddings

**Responsibilities**:
- Parse PDF files from `/raw_pdfs/` folder
- Chunk text into 500-1000 token segments with 100 token overlap
- Generate embeddings using sentence transformer
- Store in Vector DB with metadata
- Handle parsing errors gracefully

**Key Methods**:
```python
class IngestionPipeline:
    async def ingest_pdfs(self, pdf_dir: Path) -> IngestionReport
    
    async def ingest_org_metadata(self, org_id: str, metadata: dict) -> IngestionReport
    
    async def parse_pdf(self, pdf_path: Path) -> list[str]  # Returns pages
    
    async def chunk_text(self, text: str) -> list[TextChunk]
    
    async def generate_embeddings(self, chunks: list[TextChunk]) -> list[Embedding]
    
    async def store_embeddings(self, embeddings: list[Embedding]) -> None
```

**Chunking Strategy**:
- Target chunk size: 500-1000 tokens
- Overlap: 100 tokens between consecutive chunks
- Chunk at natural boundaries (paragraphs, sections)
- Preserve context across chunk boundaries
- Handle tables by converting to structured text

**PDF Parsing**:
- Use `PyPDF2` or `pdfplumber` for text extraction
- Fallback to OCR (`pytesseract`) for image-based PDFs
- Extract metadata (title, author, page count)
- Handle multi-column layouts

**Embedding Model**:
- Use `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions)
- Batch processing for efficiency (32 chunks per batch)
- Normalize embeddings to unit length
- Cache embeddings to avoid regeneration

### 8. Vector Database (`knowledge_base/vector_store/`)

**Purpose**: Store and query document embeddings

**Technology**: ChromaDB with persistent storage

**Configuration**:
```python
import chromadb
from chromadb.config import Settings

client = chromadb.PersistentClient(
    path="knowledge_base/vector_store/",
    settings=Settings(
        anonymized_telemetry=False,
        allow_reset=True
    )
)

collection = client.get_or_create_collection(
    name="salesforce_knowledge",
    metadata={"hnsw:space": "cosine"}
)
```

**Schema**:
- **Documents**: Text chunks
- **Embeddings**: 384-dimensional vectors
- **Metadata**: `{source_file, page_number, org_id, doc_type, timestamp}`
- **IDs**: UUID4 for each chunk

**Operations**:
```python
# Add documents
collection.add(
    documents=[chunk.text],
    embeddings=[chunk.embedding],
    metadatas=[chunk.metadata],
    ids=[chunk.id]
)

# Query
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=5,
    where={"org_id": org_id}  # Optional filter
)
```

**Performance Optimizations**:
- Use HNSW index for fast approximate nearest neighbor search
- Batch insertions (100 documents per batch)
- Implement metadata indexing for fast filtering
- Persist to disk for durability

### 9. RAG Agent (`agents/rag_agent/agent.py`)

**Purpose**: Handle Q&A queries with context retrieval

**Responsibilities**:
- Retrieve relevant context from RAG Engine
- Generate responses using LLM with context
- Include source citations in responses
- Support multi-turn conversations via Memory Manager
- Prioritize org-specific context when org is set

**Key Methods**:
```python
class RAGAgent:
    async def run(
        self, 
        query: str, 
        session_id: str, 
        org_id: str | None = None
    ) -> dict
    
    async def _retrieve_context(
        self, 
        query: str, 
        org_id: str | None
    ) -> str
    
    async def _generate_response(
        self, 
        query: str, 
        context: str, 
        history: list[Message]
    ) -> str
```

**Prompt Template**:
```
System: You are a Salesforce expert assistant. Answer questions using the provided context.

Context:
{retrieved_context}

Conversation History:
{conversation_history}

User: {query}