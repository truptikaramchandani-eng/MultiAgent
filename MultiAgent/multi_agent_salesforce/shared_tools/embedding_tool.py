"""Embedding generation tool for knowledge base ingestion.

This module provides functionality for generating embeddings from text chunks
using sentence transformers. It includes batch processing, normalization,
and caching capabilities for efficient embedding generation.

**Validates: Requirements 2.3, 16.1, 16.2, 16.3, 16.4, 16.5, 16.6**
"""

import logging
import hashlib
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
import numpy as np
from sentence_transformers import SentenceTransformer


logger = logging.getLogger(__name__)


@dataclass
class Embedding:
    """An embedding vector with metadata.
    
    Attributes:
        vector: The embedding vector (normalized to unit length)
        text: The original text that was embedded
        model_name: Name of the model used for embedding
        dimensions: Number of dimensions in the embedding
        metadata: Additional metadata (chunk_id, source, etc.)
    """
    vector: np.ndarray
    text: str
    model_name: str
    dimensions: int
    metadata: Optional[Dict[str, Any]] = None
    
    def to_list(self) -> List[float]:
        """Convert numpy array to list for serialization."""
        return self.vector.tolist()


class EmbeddingGenerator:
    """Generate embeddings for text chunks using sentence transformers.
    
    This class implements:
    - Embedding generation using sentence-transformers/all-MiniLM-L6-v2 (384 dimensions)
    - Batch processing (32 chunks per batch) for efficiency
    - Normalization of embeddings to unit length
    - Caching to avoid regenerating embeddings for unchanged content
    
    **Validates: Requirements 2.3, 16.1, 16.2, 16.3, 16.4, 16.5, 16.6**
    """
    
    # Default model: all-MiniLM-L6-v2 (384 dimensions, fast and efficient)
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
        self.cache_dir = cache_dir
        
        # Initialize cache directory if specified
        if self.cache_dir:
            self.cache_dir = Path(self.cache_dir)
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Embedding cache enabled at: {self.cache_dir}")
        
        # Load the sentence transformer model
        logger.info(f"Loading embedding model: {model_name}")
        try:
            self.model = SentenceTransformer(model_name, device=device)
            self.dimensions = self.model.get_sentence_embedding_dimension()
            logger.info(
                f"Model loaded successfully: {model_name} "
                f"({self.dimensions} dimensions)"
            )
        except Exception as e:
            logger.error(f"Failed to load model {model_name}: {e}")
            raise
        
        # Statistics
        self.stats = {
            "embeddings_generated": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "batches_processed": 0
        }
    
    def generate(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        normalize: bool = True,
        show_progress: bool = False
    ) -> List[Embedding]:
        """Generate embeddings for a list of texts.
        
        **Validates: Requirements 16.2, 16.3, 16.4, 16.5**
        
        Args:
            texts: List of text strings to embed
            metadatas: Optional list of metadata dicts (one per text)
            normalize: Whether to normalize embeddings to unit length (default: True)
            show_progress: Whether to show progress bar (default: False)
            
        Returns:
            List of Embedding objects
        """
        if not texts:
            logger.warning("Empty text list provided for embedding generation")
            return []
        
        if metadatas is None:
            metadatas = [None] * len(texts)
        
        if len(texts) != len(metadatas):
            raise ValueError(
                f"Length mismatch: {len(texts)} texts but {len(metadatas)} metadatas"
            )
        
        logger.info(f"Generating embeddings for {len(texts)} texts")
        
        embeddings = []
        
        # Process in batches
        for batch_start in range(0, len(texts), self.batch_size):
            batch_end = min(batch_start + self.batch_size, len(texts))
            batch_texts = texts[batch_start:batch_end]
            batch_metadatas = metadatas[batch_start:batch_end]
            
            # Check cache for each text in batch
            batch_embeddings = self._generate_batch(
                batch_texts,
                batch_metadatas,
                normalize=normalize
            )
            
            embeddings.extend(batch_embeddings)
            
            self.stats["batches_processed"] += 1
            
            if show_progress:
                progress = (batch_end / len(texts)) * 100
                logger.info(f"Progress: {progress:.1f}% ({batch_end}/{len(texts)})")
        
        logger.info(
            f"Generated {len(embeddings)} embeddings "
            f"(cache hits: {self.stats['cache_hits']}, "
            f"cache misses: {self.stats['cache_misses']})"
        )
        
        return embeddings
    
    def generate_single(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
        normalize: bool = True
    ) -> Embedding:
        """Generate embedding for a single text.
        
        Args:
            text: Text string to embed
            metadata: Optional metadata dict
            normalize: Whether to normalize embedding to unit length
            
        Returns:
            Embedding object
        """
        embeddings = self.generate([text], [metadata], normalize=normalize)
        return embeddings[0]
    
    def _generate_batch(
        self,
        texts: List[str],
        metadatas: List[Optional[Dict[str, Any]]],
        normalize: bool = True
    ) -> List[Embedding]:
        """Generate embeddings for a batch of texts.
        
        **Validates: Requirements 16.2, 16.3, 16.4, 16.5, 16.6**
        
        Args:
            texts: List of text strings
            metadatas: List of metadata dicts
            normalize: Whether to normalize embeddings
            
        Returns:
            List of Embedding objects
        """
        embeddings = []
        texts_to_embed = []
        text_indices = []
        
        # Check cache for each text
        for i, text in enumerate(texts):
            if self.cache_dir:
                cached_embedding = self._load_from_cache(text)
                if cached_embedding is not None:
                    # Update metadata if provided
                    if metadatas[i]:
                        cached_embedding.metadata = metadatas[i]
                    embeddings.append((i, cached_embedding))
                    self.stats["cache_hits"] += 1
                    continue
            
            # Not in cache, need to generate
            texts_to_embed.append(text)
            text_indices.append(i)
            self.stats["cache_misses"] += 1
        
        # Generate embeddings for texts not in cache
        if texts_to_embed:
            try:
                # Generate embeddings using the model
                vectors = self.model.encode(
                    texts_to_embed,
                    convert_to_numpy=True,
                    normalize_embeddings=normalize,
                    show_progress_bar=False
                )
                
                # Create Embedding objects
                for idx, (text_idx, text) in enumerate(zip(text_indices, texts_to_embed)):
                    vector = vectors[idx]
                    
                    # Additional normalization if requested (model may not normalize)
                    if normalize:
                        vector = self._normalize_vector(vector)
                    
                    embedding = Embedding(
                        vector=vector,
                        text=text,
                        model_name=self.model_name,
                        dimensions=self.dimensions,
                        metadata=metadatas[text_idx]
                    )
                    
                    embeddings.append((text_idx, embedding))
                    self.stats["embeddings_generated"] += 1
                    
                    # Save to cache
                    if self.cache_dir:
                        self._save_to_cache(text, embedding)
                
            except Exception as e:
                logger.error(f"Failed to generate embeddings for batch: {e}")
                raise
        
        # Sort by original index and return embeddings only
        embeddings.sort(key=lambda x: x[0])
        return [emb for _, emb in embeddings]
    
    def _normalize_vector(self, vector: np.ndarray) -> np.ndarray:
        """Normalize a vector to unit length.
        
        **Validates: Requirement 16.3**
        
        Args:
            vector: Input vector
            
        Returns:
            Normalized vector with unit length
        """
        norm = np.linalg.norm(vector)
        if norm == 0:
            logger.warning("Zero vector encountered, returning as-is")
            return vector
        return vector / norm
    
    def _get_cache_key(self, text: str) -> str:
        """Generate a cache key for a text.
        
        Uses SHA256 hash of the text combined with model name.
        
        Args:
            text: Input text
            
        Returns:
            Cache key (hex string)
        """
        # Combine text and model name for cache key
        cache_input = f"{self.model_name}:{text}"
        return hashlib.sha256(cache_input.encode()).hexdigest()
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """Get the file path for a cache key.
        
        Args:
            cache_key: Cache key
            
        Returns:
            Path to cache file
        """
        # Use subdirectories to avoid too many files in one directory
        subdir = cache_key[:2]
        cache_subdir = self.cache_dir / subdir
        cache_subdir.mkdir(exist_ok=True)
        return cache_subdir / f"{cache_key}.json"
    
    def _save_to_cache(self, text: str, embedding: Embedding) -> None:
        """Save an embedding to cache.
        
        **Validates: Requirement 16.5**
        
        Args:
            text: Original text
            embedding: Embedding object to cache
        """
        if not self.cache_dir:
            return
        
        try:
            cache_key = self._get_cache_key(text)
            cache_path = self._get_cache_path(cache_key)
            
            # Serialize embedding
            cache_data = {
                "text": text,
                "vector": embedding.to_list(),
                "model_name": embedding.model_name,
                "dimensions": embedding.dimensions
            }
            
            # Write to cache file
            with open(cache_path, 'w') as f:
                json.dump(cache_data, f)
            
            logger.debug(f"Saved embedding to cache: {cache_key}")
            
        except Exception as e:
            logger.warning(f"Failed to save embedding to cache: {e}")
    
    def _load_from_cache(self, text: str) -> Optional[Embedding]:
        """Load an embedding from cache.
        
        **Validates: Requirement 16.5**
        
        Args:
            text: Text to look up
            
        Returns:
            Embedding object if found in cache, None otherwise
        """
        if not self.cache_dir:
            return None
        
        try:
            cache_key = self._get_cache_key(text)
            cache_path = self._get_cache_path(cache_key)
            
            if not cache_path.exists():
                return None
            
            # Load from cache file
            with open(cache_path, 'r') as f:
                cache_data = json.load(f)
            
            # Verify model name matches
            if cache_data["model_name"] != self.model_name:
                logger.debug(
                    f"Cache model mismatch: {cache_data['model_name']} != {self.model_name}"
                )
                return None
            
            # Reconstruct embedding
            embedding = Embedding(
                vector=np.array(cache_data["vector"], dtype=np.float32),
                text=cache_data["text"],
                model_name=cache_data["model_name"],
                dimensions=cache_data["dimensions"],
                metadata=None  # Metadata will be set by caller
            )
            
            logger.debug(f"Loaded embedding from cache: {cache_key}")
            return embedding
            
        except Exception as e:
            logger.warning(f"Failed to load embedding from cache: {e}")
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
    
    def get_stats(self) -> Dict[str, int]:
        """Get embedding generation statistics.
        
        Returns:
            Dictionary with statistics
        """
        return self.stats.copy()
    
    def reset_stats(self) -> None:
        """Reset statistics counters."""
        self.stats = {
            "embeddings_generated": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "batches_processed": 0
        }


def create_embedding_generator(
    cache_dir: Optional[str] = None,
    **kwargs
) -> EmbeddingGenerator:
    """Factory function to create an EmbeddingGenerator.
    
    Args:
        cache_dir: Optional cache directory path
        **kwargs: Additional arguments for EmbeddingGenerator
        
    Returns:
        EmbeddingGenerator instance
    """
    cache_path = Path(cache_dir) if cache_dir else None
    return EmbeddingGenerator(cache_dir=cache_path, **kwargs)
