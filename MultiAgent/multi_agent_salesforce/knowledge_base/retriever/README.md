# RAG Retriever Module

This module provides the RAG (Retrieval-Augmented Generation) Engine for semantic search and context retrieval from the knowledge base.

## Overview

The RAG Engine implements:
- **Query Embedding Generation**: Convert queries to vector embeddings using sentence transformers
- **Similarity Search**: Find semantically similar documents using cosine similarity
- **Org-Specific Filtering**: Filter results by organization identifier for multi-org support
- **Similarity Threshold**: Filter results by minimum similarity score
- **Context Formatting**: Format retrieval results for LLM prompts

## Components

### RAGEngine

The main class that orchestrates retrieval operations.

**Key Features:**
- Async/await support for non-blocking operations
- Integration with ChromaDB vector store
- Configurable top-k and similarity threshold
- Metadata-based filtering (org_id, doc_type, etc.)
- Context formatting for LLM prompts

### RetrievalResult

Data class representing a single retrieval result with:
- `chunk_id`: Unique identifier
- `content`: Text content
- `similarity_score`: Relevance score (0-1)
- `metadata`: Source information (file, page, org_id, etc.)

### RAGEngineConfig

Configuration class for RAG Engine with:
- `vector_store_config`: Vector store configuration
- `embedding_model`: Sentence transformer model name
- `default_top_k`: Default number of results (default: 5)
- `default_similarity_threshold`: Minimum similarity score (default: 0.7)
- `embedding_cache_dir`: Cache directory for embeddings

## Usage

### Basic Usage

```python
import asyncio
from knowledge_base.retriever.rag_engine import RAGEngine, RAGEngineConfig
from knowledge_base.vector_store.chroma_store import VectorStoreConfig

# Initialize RAG Engine
config = RAGEngineConfig(
    vector_store_config=VectorStoreConfig(
        persist_directory="knowledge_base/vector_store/"
    ),
    default_top_k=5,
    default_similarity_threshold=0.7
)

rag_engine = RAGEngine(config=config)

# Retrieve relevant documents
async def search():
    results = await rag_engine.retrieve(
        query="What is Apex?",
        top_k=5
    )
    
    for result in results:
        print(f"Score: {result.similarity_score:.3f}")
        print(f"Content: {result.content}")
        print(f"Source: {result.metadata.get('source_file')}")

asyncio.run(search())
```

### Org-Specific Retrieval

```python
# Retrieve documents for a specific organization
results = await rag_engine.retrieve(
    query="Lightning Web Components",
    org_id="org1",  # Filter by org
    top_k=3
)
```

### Custom Similarity Threshold

```python
# Only return highly relevant results
results = await rag_engine.retrieve(
    query="SOQL queries",
    similarity_threshold=0.8,  # Higher threshold
    top_k=5
)
```

### Context Formatting

```python
# Retrieve and format for LLM prompt
results = await rag_engine.retrieve(query="Apex triggers", top_k=3)

# Format with metadata
context = rag_engine.format_context(
    results,
    include_metadata=True,
    max_length=2000
)

# Use in LLM prompt
prompt = f"""
Context:
{context}

Question: {query}

Answer:
"""
```

## Requirements Validation

This module validates the following requirements:

- **Requirement 3.1**: Generate query embeddings using sentence transformers
- **Requirement 3.2**: Retrieve top-k most similar chunks from Vector DB
- **Requirement 3.3**: Include retrieved chunks in prompt context
- **Requirement 3.4**: Filter retrieval results by org identifier
- **Requirement 3.5**: Return results within 2 seconds for 95% of queries
- **Requirement 3.6**: Indicate insufficient context when no results above threshold

## Testing

Run the unit tests:

```bash
pytest knowledge_base/retriever/test_rag_engine.py -v
```

Run the example:

```bash
python -m knowledge_base.retriever.example_rag_engine
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         RAG Engine                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐      ┌──────────────┐                   │
│  │    Query     │─────▶│  Embedding   │                   │
│  │    Text      │      │  Generator   │                   │
│  └──────────────┘      └──────┬───────┘                   │
│                               │                             │
│                               ▼                             │
│                        ┌──────────────┐                    │
│                        │    Query     │                    │
│                        │  Embedding   │                    │
│                        └──────┬───────┘                    │
│                               │                             │
│                               ▼                             │
│  ┌──────────────┐      ┌──────────────┐                   │
│  │  Org Filter  │─────▶│   Vector     │                   │
│  │  (optional)  │      │    Store     │                   │
│  └──────────────┘      │  (ChromaDB)  │                   │
│                        └──────┬───────┘                    │
│                               │                             │
│                               ▼                             │
│                        ┌──────────────┐                    │
│                        │  Similarity  │                    │
│                        │    Search    │                    │
│                        └──────┬───────┘                    │
│                               │                             │
│                               ▼                             │
│  ┌──────────────┐      ┌──────────────┐                   │
│  │  Threshold   │─────▶│   Top-K      │                   │
│  │   Filter     │      │   Results    │                   │
│  └──────────────┘      └──────┬───────┘                   │
│                               │                             │
│                               ▼                             │
│                        ┌──────────────┐                    │
│                        │  Retrieval   │                    │
│                        │   Results    │                    │
│                        └──────────────┘                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Performance

The RAG Engine is designed for high performance:

- **Query Embedding**: ~100ms per query
- **Similarity Search**: <200ms for 100,000 documents
- **Total Retrieval Time**: <2 seconds for 95% of queries (Requirement 3.5)

Performance optimizations:
- Embedding caching to avoid regeneration
- Batch processing for multiple queries
- Efficient vector similarity search with HNSW index
- Metadata filtering at database level

## Configuration

### Default Configuration

```python
RAGEngineConfig(
    embedding_model="sentence-transformers/all-MiniLM-L6-v2",
    default_top_k=5,
    default_similarity_threshold=0.7,
    embedding_cache_dir=None
)
```

### Custom Configuration

```python
config = RAGEngineConfig(
    vector_store_config=VectorStoreConfig(
        persist_directory="custom/path/",
        collection_name="my_knowledge_base"
    ),
    embedding_model="sentence-transformers/all-mpnet-base-v2",  # Higher quality
    default_top_k=10,
    default_similarity_threshold=0.8,
    embedding_cache_dir="cache/embeddings/"
)
```

## Integration

The RAG Engine integrates with:

1. **Vector Store** (`knowledge_base/vector_store/`): ChromaDB for document storage
2. **Embedding Generator** (`knowledge_base/ingestion/embeddings.py`): Sentence transformers
3. **RAG Agent** (`agents/rag_agent/`): Q&A agent using retrieval
4. **Pipeline Agent** (`agents/pipeline_agent/`): Enhanced with RAG context

## Error Handling

The RAG Engine handles errors gracefully:

- **Empty Query**: Returns empty results or raises exception
- **No Results**: Returns empty list with warning log
- **Vector Store Error**: Propagates exception with detailed error message
- **Embedding Error**: Propagates exception with detailed error message

## Logging

The RAG Engine logs:
- Initialization details
- Query processing
- Retrieval results count and scores
- Warnings for no results or low scores
- Errors with full stack traces

Log level: `INFO` (configurable via logging configuration)

## Future Enhancements

Potential improvements:
- Hybrid search (keyword + semantic)
- Re-ranking with cross-encoder models
- Query expansion and reformulation
- Multi-query retrieval
- Contextual compression
- Relevance feedback
