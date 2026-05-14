"""RAG tool for shared agent access.

This module provides a tool interface for agents to access the RAG Engine
for knowledge retrieval during their execution.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.7**
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from .rag_engine import RAGEngine, RAGEngineConfig, RetrievalResult


logger = logging.getLogger(__name__)


@dataclass
class RAGToolConfig:
    """Configuration for RAG Tool.
    
    Attributes:
        rag_engine_config: Configuration for the underlying RAG Engine
        default_top_k: Default number of results to retrieve
        default_similarity_threshold: Default minimum similarity score
        include_metadata_in_context: Whether to include metadata in formatted context
        max_context_length: Maximum length for formatted context
    """
    rag_engine_config: Optional[RAGEngineConfig] = None
    default_top_k: int = 5
    default_similarity_threshold: float = 0.7
    include_metadata_in_context: bool = True
    max_context_length: int = 4000


class RAGTool:
    """RAG Tool for agent access to knowledge base.
    
    This tool provides a simplified interface for agents to:
    - Query the knowledge base
    - Retrieve relevant context
    - Format results for LLM prompts
    
    **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.7**
    """
    
    def __init__(self, config: Optional[RAGToolConfig] = None):
        """Initialize the RAG Tool.
        
        Args:
            config: RAG Tool configuration (uses defaults if not provided)
        """
        self.config = config or RAGToolConfig()
        
        logger.info("Initializing RAG Tool")
        
        # Initialize RAG Engine
        try:
            self.rag_engine = RAGEngine(config=self.config.rag_engine_config)
            logger.info("RAG Engine initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize RAG Engine: {e}")
            raise
        
        logger.info("RAG Tool initialized successfully")
    
    async def query(
        self,
        query: str,
        org_id: Optional[str] = None,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None
    ) -> List[RetrievalResult]:
        """Query the knowledge base for relevant documents.
        
        **Validates: Requirements 3.1, 3.2, 3.4**
        
        Args:
            query: Query text
            org_id: Optional org identifier for filtering
            top_k: Number of results to return (default: from config)
            similarity_threshold: Minimum similarity score (default: from config)
            
        Returns:
            List of RetrievalResult objects
        """
        # Use defaults if not specified
        if top_k is None:
            top_k = self.config.default_top_k
        if similarity_threshold is None:
            similarity_threshold = self.config.default_similarity_threshold
        
        logger.info(
            f"RAG Tool query: '{query[:50]}...', org_id={org_id}, "
            f"top_k={top_k}, threshold={similarity_threshold}"
        )
        
        try:
            results = await self.rag_engine.retrieve(
                query=query,
                org_id=org_id,
                top_k=top_k,
                similarity_threshold=similarity_threshold
            )
            
            logger.info(f"RAG Tool returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"RAG Tool query failed: {e}")
            raise
    
    async def get_context(
        self,
        query: str,
        org_id: Optional[str] = None,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        include_metadata: Optional[bool] = None,
        max_length: Optional[int] = None
    ) -> str:
        """Query knowledge base and return formatted context string.
        
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4**
        
        Args:
            query: Query text
            org_id: Optional org identifier for filtering
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score
            include_metadata: Whether to include metadata in context
            max_length: Maximum length for context string
            
        Returns:
            Formatted context string ready for LLM prompt
        """
        # Use defaults if not specified
        if include_metadata is None:
            include_metadata = self.config.include_metadata_in_context
        if max_length is None:
            max_length = self.config.max_context_length
        
        logger.info(f"RAG Tool get_context: '{query[:50]}...', org_id={org_id}")
        
        try:
            # Retrieve results
            results = await self.query(
                query=query,
                org_id=org_id,
                top_k=top_k,
                similarity_threshold=similarity_threshold
            )
            
            # Format context
            context = self.rag_engine.format_context(
                results=results,
                include_metadata=include_metadata,
                max_length=max_length
            )
            
            logger.info(
                f"RAG Tool formatted context: {len(context)} chars, "
                f"{len(results)} results"
            )
            
            return context
            
        except Exception as e:
            logger.error(f"RAG Tool get_context failed: {e}")
            raise
    
    async def query_with_context(
        self,
        query: str,
        org_id: Optional[str] = None,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None
    ) -> Dict[str, Any]:
        """Query knowledge base and return both results and formatted context.
        
        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.7**
        
        Args:
            query: Query text
            org_id: Optional org identifier for filtering
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score
            
        Returns:
            Dictionary with 'results' and 'context' keys
        """
        logger.info(f"RAG Tool query_with_context: '{query[:50]}...', org_id={org_id}")
        
        try:
            # Retrieve results
            results = await self.query(
                query=query,
                org_id=org_id,
                top_k=top_k,
                similarity_threshold=similarity_threshold
            )
            
            # Format context
            context = self.rag_engine.format_context(
                results=results,
                include_metadata=self.config.include_metadata_in_context,
                max_length=self.config.max_context_length
            )
            
            return {
                "results": results,
                "context": context,
                "num_results": len(results),
                "query": query,
                "org_id": org_id
            }
            
        except Exception as e:
            logger.error(f"RAG Tool query_with_context failed: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the RAG Tool and underlying engine.
        
        Returns:
            Dictionary with statistics
        """
        engine_stats = self.rag_engine.get_stats()
        
        return {
            "rag_engine": engine_stats,
            "config": {
                "default_top_k": self.config.default_top_k,
                "default_similarity_threshold": self.config.default_similarity_threshold,
                "include_metadata_in_context": self.config.include_metadata_in_context,
                "max_context_length": self.config.max_context_length
            }
        }
    
    def __repr__(self) -> str:
        """String representation of RAG Tool."""
        return (
            f"RAGTool(top_k={self.config.default_top_k}, "
            f"threshold={self.config.default_similarity_threshold}, "
            f"documents={self.rag_engine.vector_store.count()})"
        )
