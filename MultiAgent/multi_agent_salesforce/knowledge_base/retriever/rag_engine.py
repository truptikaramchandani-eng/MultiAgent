"""RAG Engine for retrieval-augmented generation.

This module provides the core RAG Engine that implements similarity search,
org-specific filtering, and context retrieval for knowledge-based queries.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
"""

import logging
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from pathlib import Path

from ..ingestion.embeddings import EmbeddingGenerator
from ..vector_store.chroma_store import ChromaVectorStore, VectorStoreConfig, SearchResult


logger = logging.getLogger(__name__)


@dataclass
class RetrievalResult:
    """A retrieval result from the RAG Engine.
    
    Attributes:
        chunk_id: Unique identifier for the chunk
        content: The text content of the chunk
        similarity_score: Similarity score (0-1, higher is more similar)
        metadata: Metadata including source_file, page_number, org_id, etc.
    """
    chunk_id: str
    content: str
    similarity_score: float
    metadata: Dict[str, Any]
    
    def __repr__(self) -> str:
        """String representation of retrieval result."""
        return (
            f"RetrievalResult(chunk_id='{self.chunk_id[:8]}...', "
            f"score={self.similarity_score:.3f}, "
            f"org_id={self.metadata.get('org_id', 'N/A')})"
        )


@dataclass
class RAGEngineConfig:
    """Configuration for RAG Engine.
    
    Attributes:
        vector_store_config: Configuration for the vector store
        embedding_model: Name of the embedding model to use
        default_top_k: Default number of results to retrieve
        default_similarity_threshold: Default minimum similarity score
        embedding_cache_dir: Directory for caching embeddings
    """
    vector_store_config: Optional[VectorStoreConfig] = None
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    default_top_k: int = 5
    default_similarity_threshold: float = 0.7
    embedding_cache_dir: Optional[str] = None


class RAGEngine:
    """RAG Engine for retrieval-augmented generation.
    
    This engine implements:
    - Query embedding generation using sentence transformers
    - Similarity search in vector database with cosine distance
    - Org-specific filtering for multi-org support
    - Similarity threshold filtering
    - Top-k result ranking
    
    **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
    """
    
    def __init__(self, config: Optional[RAGEngineConfig] = None):
        """Initialize the RAG Engine.
        
        Args:
            config: RAG Engine configuration (uses defaults if not provided)
        """
        self.config = config or RAGEngineConfig()
        
        logger.info("Initializing RAG Engine")
        
        # Initialize vector store
        # **Validates: Requirement 3.2** (retrieve from Vector_DB)
        try:
            self.vector_store = ChromaVectorStore(
                config=self.config.vector_store_config
            )
            logger.info(
                f"Vector store initialized: {self.vector_store.count()} documents"
            )
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise
        
        # Initialize embedding generator
        # **Validates: Requirement 3.1** (generate query embedding)
        try:
            cache_dir = Path(self.config.embedding_cache_dir) if self.config.embedding_cache_dir else None
            self.embedding_generator = EmbeddingGenerator(
                model_name=self.config.embedding_model,
                cache_dir=cache_dir
            )
            logger.info(
                f"Embedding generator initialized: {self.config.embedding_model} "
                f"({self.embedding_generator.dimension} dimensions)"
            )
        except Exception as e:
            logger.error(f"Failed to initialize embedding generator: {e}")
            raise
        
        logger.info("RAG Engine initialized successfully")
    
    async def retrieve(
        self,
        query: str,
        org_id: Optional[str] = None,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None
    ) -> List[RetrievalResult]:
        """Retrieve relevant chunks for a query.
        
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
        
        Args:
            query: Query text
            org_id: Optional org identifier for filtering (validates Requirement 3.4)
            top_k: Number of results to return (default: from config)
            similarity_threshold: Minimum similarity score (default: from config)
            
        Returns:
            List of RetrievalResult objects, sorted by similarity score (descending)
        """
        # Use defaults if not specified
        if top_k is None:
            top_k = self.config.default_top_k
        if similarity_threshold is None:
            similarity_threshold = self.config.default_similarity_threshold
        
        logger.info(
            f"Retrieving documents: query='{query[:50]}...', "
            f"org_id={org_id}, top_k={top_k}, threshold={similarity_threshold}"
        )
        
        # Step 1: Generate query embedding
        # **Validates: Requirement 3.1**
        try:
            query_embedding = await self.embed_query(query)
            logger.debug(f"Generated query embedding: {len(query_embedding)} dimensions")
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            raise
        
        # Step 2: Build metadata filter for org_id if specified
        # **Validates: Requirement 3.4**
        where_filter = None
        if org_id:
            where_filter = {"org_id": org_id}
            logger.debug(f"Applying org filter: {where_filter}")
        
        # Step 3: Query vector store
        # **Validates: Requirements 3.2, 3.3**
        try:
            search_results = self.vector_store.query_single(
                query_embedding=query_embedding,
                n_results=top_k,
                where=where_filter,
                similarity_threshold=similarity_threshold
            )
            logger.info(f"Vector store returned {len(search_results)} results")
        except Exception as e:
            logger.error(f"Failed to query vector store: {e}")
            raise
        
        # Step 4: Convert to RetrievalResult objects
        retrieval_results = [
            RetrievalResult(
                chunk_id=result.id,
                content=result.content,
                similarity_score=result.similarity_score,
                metadata=result.metadata
            )
            for result in search_results
        ]
        
        # Step 5: Check if no relevant chunks found
        # **Validates: Requirement 3.6**
        if not retrieval_results:
            logger.warning(
                f"No relevant chunks found above threshold {similarity_threshold} "
                f"for query: '{query[:50]}...'"
            )
        
        logger.info(
            f"Retrieved {len(retrieval_results)} results "
            f"(avg score: {sum(r.similarity_score for r in retrieval_results) / len(retrieval_results):.3f})"
            if retrieval_results else "Retrieved 0 results"
        )
        
        return retrieval_results
    
    async def embed_query(self, query: str) -> List[float]:
        """Generate embedding for a query string.
        
        **Validates: Requirement 3.1**
        
        Args:
            query: Query text
            
        Returns:
            Embedding vector as list of floats
        """
        try:
            # Use the embedding generator's query embedding method
            embedding = self.embedding_generator.embed_query(query, normalize=True)
            logger.debug(f"Generated query embedding: {len(embedding)} dimensions")
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            raise
    
    def format_context(
        self,
        results: List[RetrievalResult],
        include_metadata: bool = True,
        max_length: Optional[int] = None
    ) -> str:
        """Format retrieval results as context string for LLM prompt.
        
        Args:
            results: List of retrieval results
            include_metadata: Whether to include metadata in formatted output
            max_length: Optional maximum length for context string (truncates if exceeded)
            
        Returns:
            Formatted context string
        """
        if not results:
            return "No relevant context found."
        
        context_parts = []
        
        for i, result in enumerate(results, 1):
            # Build context entry
            entry_parts = [f"[Context {i}]"]
            
            if include_metadata:
                # Add metadata information
                metadata_str = self._format_metadata(result.metadata)
                if metadata_str:
                    entry_parts.append(f"Source: {metadata_str}")
                entry_parts.append(f"Relevance: {result.similarity_score:.2f}")
            
            # Add content
            entry_parts.append(f"Content: {result.content}")
            
            context_parts.append("\n".join(entry_parts))
        
        # Join all context entries
        context = "\n\n".join(context_parts)
        
        # Truncate if max_length specified
        if max_length and len(context) > max_length:
            context = context[:max_length] + "\n\n[Context truncated...]"
            logger.debug(f"Context truncated to {max_length} characters")
        
        return context
    
    def _format_metadata(self, metadata: Dict[str, Any]) -> str:
        """Format metadata dictionary as readable string.
        
        Args:
            metadata: Metadata dictionary
            
        Returns:
            Formatted metadata string
        """
        parts = []
        
        # Prioritize certain fields
        priority_fields = ["source_file", "page_number", "org_id", "doc_type"]
        
        for field in priority_fields:
            if field in metadata and metadata[field]:
                parts.append(f"{field}={metadata[field]}")
        
        # Add other fields
        for key, value in metadata.items():
            if key not in priority_fields and value:
                parts.append(f"{key}={value}")
        
        return ", ".join(parts)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the RAG Engine.
        
        Returns:
            Dictionary with statistics
        """
        vector_store_stats = self.vector_store.get_stats()
        embedding_cache_stats = self.embedding_generator.get_cache_stats()
        
        return {
            "vector_store": vector_store_stats,
            "embedding_cache": embedding_cache_stats,
            "config": {
                "embedding_model": self.config.embedding_model,
                "default_top_k": self.config.default_top_k,
                "default_similarity_threshold": self.config.default_similarity_threshold
            }
        }
    
    def __repr__(self) -> str:
        """String representation of RAG Engine."""
        return (
            f"RAGEngine(model='{self.config.embedding_model}', "
            f"documents={self.vector_store.count()}, "
            f"top_k={self.config.default_top_k}, "
            f"threshold={self.config.default_similarity_threshold})"
        )
