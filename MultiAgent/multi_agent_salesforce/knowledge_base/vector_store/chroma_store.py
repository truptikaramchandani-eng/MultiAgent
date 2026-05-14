"""ChromaDB vector store implementation for knowledge base.

This module provides a ChromaDB-based vector store for storing and retrieving
document embeddings with org-specific filtering and efficient similarity search.

**Validates: Requirements 2.4, 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7**
"""

import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Dict, Any
import chromadb
from chromadb.config import Settings
from chromadb.api.models.Collection import Collection


logger = logging.getLogger(__name__)


@dataclass
class VectorStoreConfig:
    """Configuration for ChromaDB vector store.
    
    Attributes:
        persist_directory: Directory for persistent storage
        collection_name: Name of the ChromaDB collection
        distance_metric: Distance metric for similarity search (default: cosine)
        allow_reset: Whether to allow resetting the database (default: False)
    """
    persist_directory: str = "knowledge_base/vector_store/"
    collection_name: str = "salesforce_knowledge"
    distance_metric: str = "cosine"
    allow_reset: bool = False


@dataclass
class SearchResult:
    """A search result from the vector store.
    
    Attributes:
        id: Document ID
        content: Document text content
        similarity_score: Similarity score (0-1, higher is more similar)
        metadata: Document metadata
        embedding: Optional embedding vector
    """
    id: str
    content: str
    similarity_score: float
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None


class ChromaVectorStore:
    """ChromaDB-based vector store for document embeddings.
    
    This store implements:
    - Persistent storage to disk
    - Cosine similarity search
    - Metadata filtering (org_id, doc_type, etc.)
    - Batch operations for efficiency
    - Support for 100,000+ documents
    
    **Validates: Requirements 2.4, 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7**
    """
    
    def __init__(self, config: Optional[VectorStoreConfig] = None):
        """Initialize the ChromaDB vector store.
        
        **Validates: Requirements 17.1, 17.6**
        
        Args:
            config: Vector store configuration (uses defaults if not provided)
        """
        self.config = config or VectorStoreConfig()
        
        # Create persist directory if it doesn't exist
        persist_path = Path(self.config.persist_directory)
        persist_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initializing ChromaDB at: {persist_path}")
        
        # Initialize ChromaDB client with persistent storage
        # **Validates: Requirement 17.6** (persist to disk)
        try:
            self.client = chromadb.PersistentClient(
                path=str(persist_path),
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=self.config.allow_reset
                )
            )
            logger.info("ChromaDB client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB client: {e}")
            raise
        
        # Get or create collection
        # **Validates: Requirement 17.3** (cosine distance metric)
        try:
            self.collection: Collection = self.client.get_or_create_collection(
                name=self.config.collection_name,
                metadata={"hnsw:space": self.config.distance_metric}
            )
            logger.info(
                f"Collection '{self.config.collection_name}' ready "
                f"(count: {self.collection.count()})"
            )
        except Exception as e:
            logger.error(f"Failed to get/create collection: {e}")
            raise
    
    def add(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """Add documents with embeddings to the vector store.
        
        **Validates: Requirements 2.4, 17.2, 17.5, 17.7**
        
        Args:
            ids: List of unique document IDs
            embeddings: List of embedding vectors
            documents: List of document text content
            metadatas: Optional list of metadata dicts
            
        Raises:
            ValueError: If input lists have mismatched lengths
        """
        # Validate input lengths
        if not (len(ids) == len(embeddings) == len(documents)):
            raise ValueError(
                f"Input length mismatch: ids={len(ids)}, "
                f"embeddings={len(embeddings)}, documents={len(documents)}"
            )
        
        if metadatas and len(metadatas) != len(ids):
            raise ValueError(
                f"Metadata length mismatch: metadatas={len(metadatas)}, ids={len(ids)}"
            )
        
        # Initialize metadatas if not provided
        if metadatas is None:
            metadatas = [{}] * len(ids)
        
        # Ensure all metadata values are valid types for ChromaDB
        # ChromaDB supports: str, int, float, bool
        metadatas = [self._sanitize_metadata(m) for m in metadatas]
        
        # ChromaDB requires non-empty metadata dicts, add default field if empty
        for i, metadata in enumerate(metadatas):
            if not metadata:
                metadatas[i] = {"_default": "true"}
        
        logger.info(f"Adding {len(ids)} documents to vector store")
        
        try:
            # **Validates: Requirement 17.7** (incremental updates)
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(
                f"Successfully added {len(ids)} documents "
                f"(total count: {self.collection.count()})"
            )
        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {e}")
            raise
    
    def add_batch(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        batch_size: int = 100
    ) -> None:
        """Add documents in batches for efficiency.
        
        **Validates: Requirement 17.7** (incremental updates without full reindexing)
        
        Args:
            ids: List of unique document IDs
            embeddings: List of embedding vectors
            documents: List of document text content
            metadatas: Optional list of metadata dicts
            batch_size: Number of documents per batch (default: 100)
        """
        total = len(ids)
        logger.info(f"Adding {total} documents in batches of {batch_size}")
        
        for i in range(0, total, batch_size):
            batch_end = min(i + batch_size, total)
            batch_ids = ids[i:batch_end]
            batch_embeddings = embeddings[i:batch_end]
            batch_documents = documents[i:batch_end]
            batch_metadatas = metadatas[i:batch_end] if metadatas else None
            
            logger.debug(
                f"Processing batch {i // batch_size + 1}/{(total + batch_size - 1) // batch_size}"
            )
            
            try:
                self.add(
                    ids=batch_ids,
                    embeddings=batch_embeddings,
                    documents=batch_documents,
                    metadatas=batch_metadatas
                )
            except Exception as e:
                logger.error(f"Failed to add batch starting at index {i}: {e}")
                # Continue with next batch instead of failing completely
                logger.warning(f"Skipping batch {i // batch_size + 1} due to error")
                continue
        
        logger.info(f"Batch addition complete (total count: {self.collection.count()})")
    
    def query(
        self,
        query_embeddings: List[List[float]],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        include: Optional[List[str]] = None
    ) -> List[List[SearchResult]]:
        """Query the vector store for similar documents.
        
        **Validates: Requirements 17.3, 17.4, 17.5**
        
        Args:
            query_embeddings: List of query embedding vectors
            n_results: Number of results to return per query (default: 5)
            where: Optional metadata filter (e.g., {"org_id": "org123"})
            include: Optional list of fields to include (default: ["documents", "metadatas", "distances"])
            
        Returns:
            List of search result lists (one list per query embedding)
        """
        if include is None:
            include = ["documents", "metadatas", "distances"]
        
        logger.debug(
            f"Querying vector store: n_results={n_results}, "
            f"where={where}, include={include}"
        )
        
        try:
            # **Validates: Requirements 17.3, 17.4** (similarity search with metadata filtering)
            results = self.collection.query(
                query_embeddings=query_embeddings,
                n_results=n_results,
                where=where,
                include=include
            )
            
            # Convert to SearchResult objects
            search_results = []
            
            for i in range(len(query_embeddings)):
                query_results = []
                
                # Get results for this query
                ids = results.get("ids", [[]])[i]
                documents = results.get("documents", [[]])[i]
                metadatas = results.get("metadatas", [[]])[i]
                distances = results.get("distances", [[]])[i]
                embeddings = results.get("embeddings", [[]])[i] if "embeddings" in include else [None] * len(ids)
                
                for j in range(len(ids)):
                    # Convert distance to similarity score (1 - distance for cosine)
                    # ChromaDB returns distances, we convert to similarity (0-1, higher is better)
                    similarity = 1.0 - distances[j] if distances else 0.0
                    
                    result = SearchResult(
                        id=ids[j],
                        content=documents[j],
                        similarity_score=similarity,
                        metadata=metadatas[j] if metadatas else {},
                        embedding=embeddings[j] if embeddings[j] else None
                    )
                    query_results.append(result)
                
                search_results.append(query_results)
            
            logger.debug(f"Query returned {len(search_results)} result sets")
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to query vector store: {e}")
            raise
    
    def query_single(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        similarity_threshold: float = 0.0
    ) -> List[SearchResult]:
        """Query the vector store with a single embedding.
        
        Convenience method for single query operations.
        
        **Validates: Requirements 17.3, 17.4, 17.5**
        
        Args:
            query_embedding: Query embedding vector
            n_results: Number of results to return (default: 5)
            where: Optional metadata filter (e.g., {"org_id": "org123"})
            similarity_threshold: Minimum similarity score (0-1, default: 0.0)
            
        Returns:
            List of search results
        """
        results = self.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where
        )
        
        # Filter by similarity threshold
        filtered_results = [
            r for r in results[0]
            if r.similarity_score >= similarity_threshold
        ]
        
        logger.debug(
            f"Query returned {len(filtered_results)} results "
            f"(threshold: {similarity_threshold})"
        )
        
        return filtered_results
    
    def get(
        self,
        ids: Optional[List[str]] = None,
        where: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        include: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get documents by IDs or metadata filter.
        
        Args:
            ids: Optional list of document IDs to retrieve
            where: Optional metadata filter
            limit: Optional maximum number of results
            include: Optional list of fields to include
            
        Returns:
            Dictionary with ids, documents, metadatas, embeddings
        """
        if include is None:
            include = ["documents", "metadatas"]
        
        try:
            results = self.collection.get(
                ids=ids,
                where=where,
                limit=limit,
                include=include
            )
            logger.debug(f"Retrieved {len(results.get('ids', []))} documents")
            return results
        except Exception as e:
            logger.error(f"Failed to get documents: {e}")
            raise
    
    def update(
        self,
        ids: List[str],
        embeddings: Optional[List[List[float]]] = None,
        documents: Optional[List[str]] = None,
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """Update existing documents in the vector store.
        
        **Validates: Requirement 17.7** (incremental updates)
        
        Args:
            ids: List of document IDs to update
            embeddings: Optional new embeddings
            documents: Optional new documents
            metadatas: Optional new metadatas
        """
        if metadatas:
            metadatas = [self._sanitize_metadata(m) for m in metadatas]
        
        logger.info(f"Updating {len(ids)} documents")
        
        try:
            self.collection.update(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Successfully updated {len(ids)} documents")
        except Exception as e:
            logger.error(f"Failed to update documents: {e}")
            raise
    
    def delete(
        self,
        ids: Optional[List[str]] = None,
        where: Optional[Dict[str, Any]] = None
    ) -> None:
        """Delete documents from the vector store.
        
        Args:
            ids: Optional list of document IDs to delete
            where: Optional metadata filter for deletion
        """
        logger.info(f"Deleting documents: ids={ids}, where={where}")
        
        try:
            self.collection.delete(ids=ids, where=where)
            logger.info("Documents deleted successfully")
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            raise
    
    def count(self) -> int:
        """Get the total number of documents in the vector store.
        
        **Validates: Requirement 17.2** (support for 100,000+ documents)
        
        Returns:
            Total document count
        """
        try:
            count = self.collection.count()
            logger.debug(f"Vector store contains {count} documents")
            return count
        except Exception as e:
            logger.error(f"Failed to get document count: {e}")
            raise
    
    def reset(self) -> None:
        """Reset the vector store (delete all documents).
        
        Warning: This operation is irreversible!
        """
        if not self.config.allow_reset:
            raise RuntimeError(
                "Reset is not allowed. Set allow_reset=True in config to enable."
            )
        
        logger.warning("Resetting vector store - all documents will be deleted!")
        
        try:
            self.client.delete_collection(name=self.config.collection_name)
            self.collection = self.client.create_collection(
                name=self.config.collection_name,
                metadata={"hnsw:space": self.config.distance_metric}
            )
            logger.info("Vector store reset complete")
        except Exception as e:
            logger.error(f"Failed to reset vector store: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store.
        
        Returns:
            Dictionary with statistics
        """
        try:
            count = self.count()
            
            # Get sample metadata to determine available fields
            sample = self.collection.peek(limit=1)
            metadata_fields = set()
            if sample.get("metadatas"):
                for metadata in sample["metadatas"]:
                    metadata_fields.update(metadata.keys())
            
            return {
                "collection_name": self.config.collection_name,
                "total_documents": count,
                "persist_directory": self.config.persist_directory,
                "distance_metric": self.config.distance_metric,
                "metadata_fields": list(metadata_fields)
            }
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {
                "collection_name": self.config.collection_name,
                "error": str(e)
            }
    
    def _sanitize_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize metadata to ensure compatibility with ChromaDB.
        
        ChromaDB only supports: str, int, float, bool
        This method converts or removes unsupported types.
        
        Args:
            metadata: Original metadata dict
            
        Returns:
            Sanitized metadata dict
        """
        sanitized = {}
        
        for key, value in metadata.items():
            # Skip None values
            if value is None:
                continue
            
            # Convert supported types
            if isinstance(value, (str, int, float, bool)):
                sanitized[key] = value
            elif isinstance(value, (list, tuple)):
                # Convert lists/tuples to comma-separated strings
                sanitized[key] = ",".join(str(v) for v in value)
            elif isinstance(value, dict):
                # Convert dicts to JSON strings
                import json
                sanitized[key] = json.dumps(value)
            else:
                # Convert other types to strings
                sanitized[key] = str(value)
        
        return sanitized
    
    def __repr__(self) -> str:
        """String representation of the vector store."""
        return (
            f"ChromaVectorStore(collection='{self.config.collection_name}', "
            f"count={self.count()}, path='{self.config.persist_directory}')"
        )
