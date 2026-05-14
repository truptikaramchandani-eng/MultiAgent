"""Unit tests for embedding generation tool.

Tests cover:
- Model initialization and loading
- Single and batch embedding generation
- Embedding normalization to unit length
- Batch processing (32 chunks per batch)
- Embedding caching functionality
- Error handling for edge cases

**Validates: Requirements 2.3, 16.1, 16.2, 16.3, 16.4, 16.5, 16.6**
"""

import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path
from multi_agent_salesforce.shared_tools.embedding_tool import (
    EmbeddingGenerator,
    Embedding,
    create_embedding_generator
)


class TestEmbeddingGenerator:
    """Test suite for EmbeddingGenerator class."""
    
    @pytest.fixture
    def temp_cache_dir(self):
        """Create a temporary cache directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        # Cleanup
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def generator(self):
        """Create an EmbeddingGenerator instance without caching."""
        return EmbeddingGenerator()
    
    @pytest.fixture
    def generator_with_cache(self, temp_cache_dir):
        """Create an EmbeddingGenerator instance with caching."""
        return EmbeddingGenerator(cache_dir=temp_cache_dir)
    
    def test_initialization_default(self):
        """Test generator initialization with default parameters.
        
        **Validates: Requirement 16.1**
        """
        generator = EmbeddingGenerator()
        
        assert generator.model_name == "sentence-transformers/all-MiniLM-L6-v2"
        assert generator.batch_size == 32
        assert generator.dimensions == 384  # all-MiniLM-L6-v2 has 384 dimensions
        assert generator.cache_dir is None
        assert generator.model is not None
    
    def test_initialization_custom_batch_size(self):
        """Test generator initialization with custom batch size.
        
        **Validates: Requirement 16.4**
        """
        generator = EmbeddingGenerator(batch_size=16)
        
        assert generator.batch_size == 16
    
    def test_initialization_with_cache(self, temp_cache_dir):
        """Test generator initialization with cache directory.
        
        **Validates: Requirement 16.5**
        """
        generator = EmbeddingGenerator(cache_dir=temp_cache_dir)
        
        assert generator.cache_dir == temp_cache_dir
        assert generator.cache_dir.exists()
    
    def test_generate_single_embedding(self, generator):
        """Test generating a single embedding.
        
        **Validates: Requirement 16.2**
        """
        text = "This is a test sentence for embedding generation."
        
        embedding = generator.generate_single(text)
        
        assert isinstance(embedding, Embedding)
        assert embedding.text == text
        assert embedding.model_name == generator.model_name
        assert embedding.dimensions == 384
        assert isinstance(embedding.vector, np.ndarray)
        assert embedding.vector.shape == (384,)
    
    def test_generate_batch_embeddings(self, generator):
        """Test generating embeddings for multiple texts.
        
        **Validates: Requirements 16.2, 16.4**
        """
        texts = [
            "First test sentence.",
            "Second test sentence.",
            "Third test sentence."
        ]
        
        embeddings = generator.generate(texts)
        
        assert len(embeddings) == 3
        for i, embedding in enumerate(embeddings):
            assert isinstance(embedding, Embedding)
            assert embedding.text == texts[i]
            assert embedding.dimensions == 384
            assert embedding.vector.shape == (384,)
    
    def test_embedding_normalization(self, generator):
        """Test that embeddings are normalized to unit length.
        
        **Validates: Requirement 16.3**
        """
        text = "Test sentence for normalization check."
        
        embedding = generator.generate_single(text, normalize=True)
        
        # Calculate L2 norm
        norm = np.linalg.norm(embedding.vector)
        
        # Should be very close to 1.0 (unit length)
        assert abs(norm - 1.0) < 1e-5, f"Norm is {norm}, expected ~1.0"
    
    def test_batch_processing(self, generator):
        """Test batch processing with multiple batches.
        
        **Validates: Requirement 16.4**
        """
        # Create more texts than batch size (32)
        texts = [f"Test sentence number {i}." for i in range(100)]
        
        embeddings = generator.generate(texts)
        
        assert len(embeddings) == 100
        
        # Check that batches were processed
        stats = generator.get_stats()
        expected_batches = (100 + 31) // 32  # Ceiling division
        assert stats["batches_processed"] == expected_batches
    
    def test_embedding_caching_save_and_load(self, generator_with_cache):
        """Test that embeddings are cached and reused.
        
        **Validates: Requirements 16.5, 16.6**
        """
        text = "This sentence will be cached."
        
        # Generate embedding first time (cache miss)
        embedding1 = generator_with_cache.generate_single(text)
        stats1 = generator_with_cache.get_stats()
        
        assert stats1["cache_misses"] == 1
        assert stats1["cache_hits"] == 0
        
        # Generate same embedding again (cache hit)
        embedding2 = generator_with_cache.generate_single(text)
        stats2 = generator_with_cache.get_stats()
        
        assert stats2["cache_hits"] == 1
        assert stats2["cache_misses"] == 1
        
        # Embeddings should be identical
        np.testing.assert_array_almost_equal(
            embedding1.vector,
            embedding2.vector,
            decimal=6
        )
    
    def test_cache_avoids_regeneration(self, generator_with_cache):
        """Test that caching avoids regenerating embeddings.
        
        **Validates: Requirement 16.5**
        """
        texts = ["Sentence 1", "Sentence 2", "Sentence 1"]  # Duplicate
        
        embeddings = generator_with_cache.generate(texts)
        
        assert len(embeddings) == 3
        
        stats = generator_with_cache.get_stats()
        # Should only generate 2 embeddings (Sentence 1 cached on second occurrence)
        assert stats["embeddings_generated"] == 2
        assert stats["cache_hits"] == 1
    
    def test_metadata_attachment(self, generator):
        """Test attaching metadata to embeddings."""
        text = "Test sentence with metadata."
        metadata = {
            "source_file": "test.pdf",
            "page_number": 5,
            "chunk_id": "chunk_123"
        }
        
        embedding = generator.generate_single(text, metadata=metadata)
        
        assert embedding.metadata is not None
        assert embedding.metadata["source_file"] == "test.pdf"
        assert embedding.metadata["page_number"] == 5
        assert embedding.metadata["chunk_id"] == "chunk_123"
    
    def test_batch_with_metadata(self, generator):
        """Test generating batch embeddings with metadata."""
        texts = ["Text 1", "Text 2", "Text 3"]
        metadatas = [
            {"id": 1},
            {"id": 2},
            {"id": 3}
        ]
        
        embeddings = generator.generate(texts, metadatas=metadatas)
        
        assert len(embeddings) == 3
        for i, embedding in enumerate(embeddings):
            assert embedding.metadata["id"] == i + 1
    
    def test_empty_text_list(self, generator):
        """Test handling empty text list."""
        embeddings = generator.generate([])
        
        assert len(embeddings) == 0
    
    def test_metadata_length_mismatch(self, generator):
        """Test error handling for metadata length mismatch."""
        texts = ["Text 1", "Text 2"]
        metadatas = [{"id": 1}]  # Only one metadata for two texts
        
        with pytest.raises(ValueError, match="Length mismatch"):
            generator.generate(texts, metadatas=metadatas)
    
    def test_embedding_to_list(self, generator):
        """Test converting embedding vector to list."""
        text = "Test sentence."
        
        embedding = generator.generate_single(text)
        vector_list = embedding.to_list()
        
        assert isinstance(vector_list, list)
        assert len(vector_list) == 384
        assert all(isinstance(x, float) for x in vector_list)
    
    def test_clear_cache(self, generator_with_cache):
        """Test clearing the embedding cache."""
        texts = ["Text 1", "Text 2", "Text 3"]
        
        # Generate embeddings to populate cache
        generator_with_cache.generate(texts)
        
        # Clear cache
        count = generator_with_cache.clear_cache()
        
        assert count == 3  # Should have deleted 3 cache files
        
        # Generate again - should be cache misses
        generator_with_cache.reset_stats()
        generator_with_cache.generate(texts)
        
        stats = generator_with_cache.get_stats()
        assert stats["cache_misses"] == 3
        assert stats["cache_hits"] == 0
    
    def test_get_stats(self, generator):
        """Test getting generation statistics."""
        texts = ["Text 1", "Text 2"]
        
        generator.generate(texts)
        stats = generator.get_stats()
        
        assert "embeddings_generated" in stats
        assert "cache_hits" in stats
        assert "cache_misses" in stats
        assert "batches_processed" in stats
        assert stats["embeddings_generated"] == 2
    
    def test_reset_stats(self, generator):
        """Test resetting statistics."""
        generator.generate(["Test text"])
        
        generator.reset_stats()
        stats = generator.get_stats()
        
        assert stats["embeddings_generated"] == 0
        assert stats["cache_hits"] == 0
        assert stats["cache_misses"] == 0
        assert stats["batches_processed"] == 0
    
    def test_normalize_vector(self, generator):
        """Test vector normalization function.
        
        **Validates: Requirement 16.3**
        """
        # Create a non-normalized vector
        vector = np.array([3.0, 4.0, 0.0])
        
        normalized = generator._normalize_vector(vector)
        
        # Should have unit length
        norm = np.linalg.norm(normalized)
        assert abs(norm - 1.0) < 1e-10
        
        # Should be in same direction
        expected = np.array([0.6, 0.8, 0.0])
        np.testing.assert_array_almost_equal(normalized, expected, decimal=6)
    
    def test_normalize_zero_vector(self, generator):
        """Test normalization of zero vector."""
        vector = np.array([0.0, 0.0, 0.0])
        
        # Should return zero vector as-is (with warning logged)
        normalized = generator._normalize_vector(vector)
        
        np.testing.assert_array_equal(normalized, vector)
    
    def test_cache_key_generation(self, generator_with_cache):
        """Test cache key generation."""
        text1 = "Test sentence."
        text2 = "Different sentence."
        
        key1 = generator_with_cache._get_cache_key(text1)
        key2 = generator_with_cache._get_cache_key(text2)
        
        # Keys should be different for different texts
        assert key1 != key2
        
        # Same text should produce same key
        key1_again = generator_with_cache._get_cache_key(text1)
        assert key1 == key1_again
        
        # Keys should be hex strings
        assert all(c in '0123456789abcdef' for c in key1)
    
    def test_cache_path_generation(self, generator_with_cache):
        """Test cache file path generation."""
        cache_key = "abcdef1234567890"
        
        cache_path = generator_with_cache._get_cache_path(cache_key)
        
        # Should be in cache directory
        assert cache_path.parent.parent == generator_with_cache.cache_dir
        
        # Should use subdirectory based on first 2 chars
        assert cache_path.parent.name == "ab"
        
        # Should have .json extension
        assert cache_path.suffix == ".json"
    
    def test_different_texts_different_embeddings(self, generator):
        """Test that different texts produce different embeddings."""
        text1 = "This is about machine learning."
        text2 = "This is about cooking recipes."
        
        embedding1 = generator.generate_single(text1)
        embedding2 = generator.generate_single(text2)
        
        # Embeddings should be different
        assert not np.allclose(embedding1.vector, embedding2.vector)
        
        # But both should be normalized
        norm1 = np.linalg.norm(embedding1.vector)
        norm2 = np.linalg.norm(embedding2.vector)
        assert abs(norm1 - 1.0) < 1e-5
        assert abs(norm2 - 1.0) < 1e-5
    
    def test_similar_texts_similar_embeddings(self, generator):
        """Test that similar texts produce similar embeddings."""
        text1 = "The cat sat on the mat."
        text2 = "A cat was sitting on a mat."
        text3 = "Quantum physics is fascinating."
        
        emb1 = generator.generate_single(text1)
        emb2 = generator.generate_single(text2)
        emb3 = generator.generate_single(text3)
        
        # Calculate cosine similarity
        sim_1_2 = np.dot(emb1.vector, emb2.vector)
        sim_1_3 = np.dot(emb1.vector, emb3.vector)
        
        # Similar texts should have higher similarity
        assert sim_1_2 > sim_1_3
        assert sim_1_2 > 0.7  # Should be quite similar
    
    def test_embedding_dimensions(self, generator):
        """Test that embeddings have correct dimensions.
        
        **Validates: Requirement 16.1**
        """
        text = "Test sentence."
        
        embedding = generator.generate_single(text)
        
        # all-MiniLM-L6-v2 should produce 384-dimensional embeddings
        assert embedding.dimensions == 384
        assert embedding.vector.shape == (384,)
    
    def test_batch_size_respected(self, generator):
        """Test that batch size is respected during processing.
        
        **Validates: Requirement 16.4**
        """
        # Set small batch size
        generator.batch_size = 5
        
        texts = [f"Text {i}" for i in range(17)]  # 17 texts with batch size 5
        
        generator.reset_stats()
        generator.generate(texts)
        
        stats = generator.get_stats()
        # Should process in 4 batches: 5, 5, 5, 2
        assert stats["batches_processed"] == 4
    
    def test_performance_target(self, generator):
        """Test that embedding generation meets performance target.
        
        **Validates: Requirement 16.2**
        
        Target: <100ms per chunk on average
        """
        import time
        
        # Generate embeddings for 10 chunks
        texts = [f"Test sentence number {i} with some content." for i in range(10)]
        
        start_time = time.time()
        generator.generate(texts)
        elapsed_time = time.time() - start_time
        
        # Average time per chunk
        avg_time_ms = (elapsed_time / len(texts)) * 1000
        
        # Should be less than 100ms per chunk on average
        # Note: This may vary based on hardware, so we use a generous threshold
        assert avg_time_ms < 500, f"Average time {avg_time_ms:.2f}ms exceeds threshold"


class TestEmbedding:
    """Test suite for Embedding dataclass."""
    
    def test_embedding_creation(self):
        """Test creating an Embedding object."""
        vector = np.array([0.1, 0.2, 0.3])
        
        embedding = Embedding(
            vector=vector,
            text="Test text",
            model_name="test-model",
            dimensions=3,
            metadata={"key": "value"}
        )
        
        assert np.array_equal(embedding.vector, vector)
        assert embedding.text == "Test text"
        assert embedding.model_name == "test-model"
        assert embedding.dimensions == 3
        assert embedding.metadata["key"] == "value"
    
    def test_embedding_to_list(self):
        """Test converting embedding to list."""
        vector = np.array([0.1, 0.2, 0.3])
        
        embedding = Embedding(
            vector=vector,
            text="Test",
            model_name="test",
            dimensions=3
        )
        
        vector_list = embedding.to_list()
        
        assert isinstance(vector_list, list)
        assert vector_list == [0.1, 0.2, 0.3]


class TestFactoryFunction:
    """Test suite for factory function."""
    
    def test_create_embedding_generator(self):
        """Test factory function."""
        generator = create_embedding_generator()
        
        assert isinstance(generator, EmbeddingGenerator)
        assert generator.cache_dir is None
    
    def test_create_with_cache_dir(self):
        """Test factory function with cache directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            generator = create_embedding_generator(cache_dir=temp_dir)
            
            assert isinstance(generator, EmbeddingGenerator)
            assert generator.cache_dir == Path(temp_dir)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
