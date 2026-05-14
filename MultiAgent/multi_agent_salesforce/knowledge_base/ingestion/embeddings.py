"""Embedding generation module for knowledge base ingestion.

This module provides functionality for generating embeddings from text chunks
using sentence transformers. It includes batch processing, normalization,
and caching capabilities for efficient embedding generation.

**Validates: Requirements 2.3, 16.1, 16.2, 16.3, 16.4, 16.5, 16.6**
"""

import hashlib
import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional, Dict
import numpy as np
from sentence_transformers import SentenceTransformer


logger = logging.getLogger(__name__)


@dataclass
class Embedding:
    """An embedding vector with metadata.
    
    Attributes:
        chunk_id: Unique identifier for the chunk
        vector: The embedding vector (normalized to unit length)
        model_name: Name of the model used to generate the embedding
        dimension: Dimensionality of the embedding
        metadata: Additional metadata from the source chunk
    """
    chunk_id: str
    vector: List[float]
    model_name: str
    dimension: int
    metadata: Optional[Dict] = None
    
    def to_dict(self) -> dict:
        """Convert embedding to dictionary for serialization."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Embedding':
        """Create embedding from dictionary."""
        return cls(**data)


class EmbeddingGenerator:
    """Generate embeddings from text chunks using sentence transformers.
    
    This generator implements:
    - Sentence transformer model (all-MiniLM-L6-v2, 384 dimensions)
    - Batch processing for efficiency (32 chunks per batch)
    - Embedding normalization to unit length
    - Caching to avoid regeneration
    
    **Validates: Requirements 2.3, 16.1, 16.2, 16.3, 16.4, 16.5, 16.6**
    """
    
    DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    DEFAULT_BATCH_SIZE = 32
    
    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        batch_size: int = DEFAULT_BATCH_SIZE,
        cache_dir: Optional[Path] = None,
        device: Optional[str] = None
    ):
        """Initialize the embedding generator.
        
        **Validates: Requirement 16.1**
        
        Args:
            model_name: Name of the sentence transformer model (default: all-MiniLM-L6-v2)
            batch_size: Number of chunks to process per batch (default: 32)
            cache_dir: Directory for caching embeddings (default: None, no caching)
            device: Device to use for model ('cpu', 'cuda', or None for auto)
        """
        self.model_name = model_name
        self.batch_size = batch_size
        self.cache_dir = Path(cache_dir) if cache_dir else None
        
        # Initialize cache directory if specified
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Embedding cache enabled at: {self.cache_dir}")
        
        # Load the sentence transformer model
        logger.info(f"Loading sentence transformer model: {model_name}")
        try:
            self.model = SentenceTransformer(model_name, device=device)
            # Use the newer method name if available, fallback to old one
            if hasattr(self.model, 'get_embedding_dimension'):
                self.dimension = self.model.get_embedding_dimension()
            else:
                self.dimension = self.model.get_sentence_embedding_dimension()
            logger.info(
                f"Model loaded successfully: {model_name} "
                f"(dimension: {self.dimension})"
            )
        except Exception as e:
            logger.error(f"Failed to load model {model_name}: {e}")
            raise
    
    def generate(
        self,
        texts: List[str],
        chunk_ids: Optional[List[str]] = None,
        metadatas: Optional[List[Dict]] = None,
        use_cache: bool = True
    ) -> List[Embedding]:
        """Generate embeddings for a list of text chunks.
        
        **Validates: Requirements 16.2, 16.3, 16.4, 16.5, 16.6**
        
        Args:
            texts: List of text strings to embed
            chunk_ids: Optional list of chunk identifiers (generated if not provided)
            metadatas: Optional list of metadata dicts (one per text)
            use_cache: Whether to use cached embeddings (default: True)
            
        Returns:
            List of Embedding objects
        """
        if not texts:
            logger.warning("Empty text list provided for embedding generation")
            return []
        
        # Generate chunk IDs if not provided
        if chunk_ids is None:
            chunk_ids = [self._generate_chunk_id(text) for text in texts]
        
        # Initialize metadatas if not provided
        if metadatas is None:
            metadatas = [None] * len(texts)
        
        # Validate input lengths match
        if len(texts) != len(chunk_ids) or len(texts) != len(metadatas):
            raise ValueError(
                f"Input length mismatch: texts={len(texts)}, "
                f"chunk_ids={len(chunk_ids)}, metadatas={len(metadatas)}"
            )
        
        embeddings = []
        cache_hits = 0
        cache_misses = 0
        
        # Check cache for existing embeddings
        texts_to_generate = []
        indices_to_generate = []
        
        for i, (text, chunk_id, metadata) in enumerate(zip(texts, chunk_ids, metadatas)):
            if use_cache and self.cache_dir:
                cached_embedding = self._load_from_cache(chunk_id)
                if cached_embedding:
                    embeddings.append((i, cached_embedding))
                    cache_hits += 1
                    continue
            
            texts_to_generate.append(text)
            indices_to_generate.append(i)
            cache_misses += 1
        
        if cache_hits > 0:
            logger.info(f"Cache hits: {cache_hits}, Cache misses: {cache_misses}")
        
        # Generate embeddings for texts not in cache
        if texts_to_generate:
            logger.info(
                f"Generating embeddings for {len(texts_to_generate)} texts "
                f"in batches of {self.batch_size}"
            )
            
            try:
                generated_embeddings = self._generate_batch(
                    texts_to_generate,
                    [chunk_ids[i] for i in indices_to_generate],
                    [metadatas[i] for i in indices_to_generate]
                )
                
                # Add generated embeddings to results
                for idx, embedding in zip(indices_to_generate, generated_embeddings):
                    embeddings.append((idx, embedding))
                    
                    # Cache the embedding
                    if self.cache_dir:
                        self._save_to_cache(embedding)
                
            except Exception as e:
                logger.error(f"Failed to generate embeddings: {e}")
                # Return partial results if some embeddings were cached
                if embeddings:
                    logger.warning(
                        f"Returning {len(embeddings)} cached embeddings due to generation failure"
                    )
                else:
                    raise
        
        # Sort embeddings by original index and extract embedding objects
        embeddings.sort(key=lambda x: x[0])
        result = [emb for _, emb in embeddings]
        
        logger.info(f"Generated {len(result)} embeddings successfully")
        
        return result
    
    def _generate_batch(
        self,
        texts: List[str],
        chunk_ids: List[str],
        metadatas: List[Optional[Dict]]
    ) -> List[Embedding]:
        """Generate embeddings in batches.
        
        **Validates: Requirements 16.2, 16.3, 16.4**
        
        Args:
            texts: List of texts to embed
            chunk_ids: List of chunk identifiers
            metadatas: List of metadata dicts
            
        Returns:
            List of Embedding objects
        """
        embeddings = []
        total_batches = (len(texts) + self.batch_size - 1) // self.batch_size
        
        for batch_idx in range(0, len(texts), self.batch_size):
            batch_end = min(batch_idx + self.batch_size, len(texts))
            batch_texts = texts[batch_idx:batch_end]
            batch_ids = chunk_ids[batch_idx:batch_end]
            batch_metadatas = metadatas[batch_idx:batch_end]
            
            current_batch = (batch_idx // self.batch_size) + 1
            logger.debug(
                f"Processing batch {current_batch}/{total_batches} "
                f"({len(batch_texts)} texts)"
            )
            
            try:
                # Generate embeddings for batch
                # **Validates: Requirement 16.2** (efficient generation)
                vectors = self.model.encode(
                    batch_texts,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                    normalize_embeddings=True  # **Validates: Requirement 16.3**
                )
                
                # Create Embedding objects
                for chunk_id, vector, metadata in zip(batch_ids, vectors, batch_metadatas):
                    embedding = Embedding(
                        chunk_id=chunk_id,
                        vector=vector.tolist(),
                        model_name=self.model_name,
                        dimension=self.dimension,
                        metadata=metadata
                    )
                    embeddings.append(embedding)
                
            except Exception as e:
                # **Validates: Requirement 16.6** (error handling)
                logger.error(
                    f"Failed to generate embeddings for batch {current_batch}: {e}"
                )
                # Skip this batch and continue with next
                logger.warning(f"Skipping batch {current_batch} due to error")
                continue
        
        return embeddings
    
    def _generate_chunk_id(self, text: str) -> str:
        """Generate a unique chunk ID from text content.
        
        Args:
            text: Text content
            
        Returns:
            Unique chunk identifier (SHA256 hash)
        """
        # Use SHA256 hash of text as chunk ID
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
    
    def _get_cache_path(self, chunk_id: str) -> Path:
        """Get the cache file path for a chunk ID.
        
        Args:
            chunk_id: Chunk identifier
            
        Returns:
            Path to cache file
        """
        # Use first 2 characters of chunk_id for subdirectory (sharding)
        subdir = chunk_id[:2]
        cache_subdir = self.cache_dir / subdir
        cache_subdir.mkdir(exist_ok=True)
        return cache_subdir / f"{chunk_id}.json"
    
    def _save_to_cache(self, embedding: Embedding) -> None:
        """Save an embedding to cache.
        
        **Validates: Requirement 16.5**
        
        Args:
            embedding: Embedding to cache
        """
        if not self.cache_dir:
            return
        
        try:
            cache_path = self._get_cache_path(embedding.chunk_id)
            with open(cache_path, 'w') as f:
                json.dump(embedding.to_dict(), f)
            logger.debug(f"Cached embedding: {embedding.chunk_id}")
        except Exception as e:
            logger.warning(f"Failed to cache embedding {embedding.chunk_id}: {e}")
    
    def _load_from_cache(self, chunk_id: str) -> Optional[Embedding]:
        """Load an embedding from cache.
        
        **Validates: Requirement 16.5**
        
        Args:
            chunk_id: Chunk identifier
            
        Returns:
            Embedding object if found in cache, None otherwise
        """
        if not self.cache_dir:
            return None
        
        try:
            cache_path = self._get_cache_path(chunk_id)
            if cache_path.exists():
                with open(cache_path, 'r') as f:
                    data = json.load(f)
                embedding = Embedding.from_dict(data)
                logger.debug(f"Loaded embedding from cache: {chunk_id}")
                return embedding
        except Exception as e:
            logger.warning(f"Failed to load cached embedding {chunk_id}: {e}")
        
        return None
    
    def clear_cache(self) -> int:
        """Clear all cached embeddings.
        
        Returns:
            Number of cache files deleted
        """
        if not self.cache_dir or not self.cache_dir.exists():
            return 0
        
        count = 0
        for cache_file in self.cache_dir.rglob("*.json"):
            try:
                cache_file.unlink()
                count += 1
            except Exception as e:
                logger.warning(f"Failed to delete cache file {cache_file}: {e}")
        
        logger.info(f"Cleared {count} cached embeddings")
        return count
    
    def get_cache_stats(self) -> Dict:
        """Get statistics about the embedding cache.
        
        Returns:
            Dictionary with cache statistics
        """
        if not self.cache_dir or not self.cache_dir.exists():
            return {
                "enabled": False,
                "cache_dir": None,
                "total_files": 0,
                "total_size_mb": 0
            }
        
        cache_files = list(self.cache_dir.rglob("*.json"))
        total_size = sum(f.stat().st_size for f in cache_files)
        
        return {
            "enabled": True,
            "cache_dir": str(self.cache_dir),
            "total_files": len(cache_files),
            "total_size_mb": total_size / (1024 * 1024)
        }
    
    def embed_query(self, query: str, normalize: bool = True) -> List[float]:
        """Generate embedding for a single query string.
        
        Convenience method for generating a single embedding (e.g., for search queries).
        
        Args:
            query: Query text
            normalize: Whether to normalize the embedding (default: True)
            
        Returns:
            Embedding vector as list of floats
        """
        vector = self.model.encode(
            query,
            convert_to_numpy=True,
            show_progress_bar=False,
            normalize_embeddings=normalize
        )
        return vector.tolist()
