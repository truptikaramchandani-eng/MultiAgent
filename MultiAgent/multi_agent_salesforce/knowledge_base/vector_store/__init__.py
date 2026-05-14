"""Vector store module for knowledge base.

This module provides ChromaDB-based vector storage for document embeddings.

**Validates: Requirements 2.4, 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7**
"""

from .chroma_store import ChromaVectorStore, VectorStoreConfig

__all__ = ["ChromaVectorStore", "VectorStoreConfig"]
