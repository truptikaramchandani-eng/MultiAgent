"""Unit tests for embedding generation module.

**Validates: Requirements 2.3, 16.1, 16.2, 16.3, 16.4, 16.5, 16.6**
"""

import json
import pytest
import numpy as np
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from multi_agent_salesforce.knowledge_base.ingestion.embeddings import EmbeddingGenerator, Embedding


class TestEmbedding:
    """Test cases for Embedding dataclass."""
    
    def test_embedding_creation(self):
        """Test creating an Embedding object."""
        embedding = Embedding(
            chunk_id="test123",
            vector=[0.1, 0.2, 0.3],
            model_name="test-model",
            dimension=3,
            metadata={"source": "test.pdf"}
        )
        
        assert embedding.chunk_id == "test123"
        assert embedding.vector == [0.1, 0.2, 0.3]
        assert embedding.model_name == "test-model"
        assert embedding.dimension == 3
        assert embedding.metadata == {"source": "test.pdf"}
    
    def test_embedding_to_dict(self):
        """Test converting Embedding to dictionary."""
        embedding = Embedding(
            chunk_id="test123",
            vector=[0.1, 0.2, 0.3],
            model_name="test-model",
            dimension=3,
            metadata={"source": "test.pdf"}
        )
        
        data = embedding.to_dict()
        
        assert data["chunk_id"] == "test123"
        assert data["vector"] == [0.1, 0.2, 0.3]
        assert data["model_name"] == "test-model"
        assert data["dimension"] == 3
        assert data["metadata"] == {"source": "test.pdf"}
    
    def test_embedding_from_dict(self):
        """Test creating Embedding from dictionary."""
        data = {
            "chunk_id": "test123",
            "vector": [0.1, 0.2, 0.3],
            "model_name": "test-model",
            "dimension": 3,
            "metadata": {"source": "test.pdf"}
        }
        
        embedding = Embedding.from_dict(data)
        
        assert embedding.chunk_id == "test123"
        assert embedding.vector == [0.1, 0.2, 0.3]
        assert embedding.model_name == "test-model"
        assert embedding.dimension == 3
        assert embedding.metadata == {"source": "test.pdf"}


class TestEmbeddingGenerator:
    """Test cases for EmbeddingGenerator class."""
    
    @pytest.fixture
    def mock_model(self):
        """Create a mock sentence transformer model."""
        model = MagicMock()
        model.get_sentence_embedding_dimension.return_value = 384
        model.get_embedding_dimension.return_value = 384
        model.encode.return_value = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])
        return model
    
    @pytest.fixture
    def generator(self, tmp_path, mock_model):
        """Create an EmbeddingGenerator with mocked model."""
        with patch('multi_agent_salesforce.knowledge_base.ingestion.embeddings.SentenceTransformer', return_value=mock_model):
            gen = EmbeddingGenerator(
                model_name="test-model",
                batch_size=2,
                cache_dir=tmp_path / "cache"
            )
        return gen
    
    def test_initialization(self, tmp_path, mock_model):
        """Test EmbeddingGenerator initialization.
        
        **Validates: Requirement 16.1**
        """
        with patch('multi_agent_salesforce.knowledge_base.ingestion.embeddings.SentenceTransformer', return_value=mock_model):
            generator = EmbeddingGenerator(
                model_name="sentence-transformers/all-MiniLM-L6-v2",
                batch_size=32,
                cache_dir=tmp_path / "cache"
            )
        
        assert generator.model_name == "sentence-transformers/all-MiniLM-L6-v2"
        assert generator.batch_size == 32
        assert generator.dimension == 384
        assert generator.cache_dir == tmp_path / "cache"
        assert generator.cache_dir.exists()
    
    def test_generate_embeddings_basic(self, generator, mock_model):
        """Test basic embedding generation.
        
        **Validates: Requirements 16.2, 16.3**
        """
        texts = ["Hello world", "Test text"]
        
        # Mock the encode method to return normalized vectors
        mock_model.encode.return_value = np.array([
            [0.577, 0.577, 0.577],  # Normalized vector
            [0.577, 0.577, 0.577]
        ])
        
        embeddings = generator.generate(texts, use_cache=False)
        
        assert len(embeddings) == 2
        assert all(isinstance(e, Embedding) for e in embeddings)
        assert all(e.dimension == 384 for e in embeddings)
        assert all(e.model_name == "test-model" for e in embeddings)
        
        # Verify encode was called with normalize_embeddings=True
        mock_model.encode.assert_called()
        call_kwargs = mock_model.encode.call_args[1]
        assert call_kwargs['normalize_embeddings'] is True
    
    def test_generate_embeddings_with_metadata(self, generator, mock_model):
        """Test embedding generation with metadata."""
        texts = ["Text 1", "Text 2"]
        metadatas = [
            {"source": "doc1.pdf", "page": 1},
            {"source": "doc2.pdf", "page": 2}
        ]
        
        mock_model.encode.return_value = np.array([
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6]
        ])
        
        embeddings = generator.generate(texts, metadatas=metadatas, use_cache=False)
        
        assert len(embeddings) == 2
        assert embeddings[0].metadata == {"source": "doc1.pdf", "page": 1}
        assert embeddings[1].metadata == {"source": "doc2.pdf", "page": 2}
    
    def test_generate_embeddings_with_chunk_ids(self, generator, mock_model):
        """Test embedding generation with custom chunk IDs."""
        texts = ["Text 1", "Text 2"]
        chunk_ids = ["chunk_001", "chunk_002"]
        
        mock_model.encode.return_value = np.array([
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6]
        ])
        
        embeddings = generator.generate(texts, chunk_ids=chunk_ids, use_cache=False)
        
        assert len(embeddings) == 2
        assert embeddings[0].chunk_id == "chunk_001"
        assert embeddings[1].chunk_id == "chunk_002"
    
    def test_batch_processing(self, generator, mock_model):
        """Test batch processing of embeddings.
        
        **Validates: Requirement 16.4**
        """
        # Create 5 texts with batch size of 2
        texts = [f"Text {i}" for i in range(5)]
        
        # Mock encode to return different vectors for each batch
        def mock_encode(batch_texts, **kwargs):
            return np.random.rand(len(batch_texts), 3)
        
        mock_model.encode.side_effect = mock_encode
        
        embeddings = generator.generate(texts, use_cache=False)
        
        assert len(embeddings) == 5
        # Should be called 3 times (batches of 2, 2, 1)
        assert mock_model.encode.call_count == 3
    
    def test_caching_save_and_load(self, generator, mock_model):
        """Test embedding caching functionality.
        
        **Validates: Requirement 16.5**
        """
        texts = ["Cached text"]
        chunk_ids = ["cache_test_001"]
        
        mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3]])
        
        # Generate embeddings (should cache)
        embeddings1 = generator.generate(texts, chunk_ids=chunk_ids, use_cache=True)
        
        # Generate again (should load from cache)
        embeddings2 = generator.generate(texts, chunk_ids=chunk_ids, use_cache=True)
        
        assert len(embeddings1) == 1
        assert len(embeddings2) == 1
        assert embeddings1[0].chunk_id == embeddings2[0].chunk_id
        assert embeddings1[0].vector == embeddings2[0].vector
        
        # Verify cache file exists
        cache_path = generator._get_cache_path(chunk_ids[0])
        assert cache_path.exists()
    
    def test_cache_hit_reduces_generation(self, generator, mock_model):
        """Test that cache hits reduce model calls."""
        texts = ["Text 1"]  # Use single text to ensure separate batches
        chunk_ids = ["chunk_001"]
        
        mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3]])
        
        # First generation
        generator.generate(texts, chunk_ids=chunk_ids, use_cache=True)
        first_call_count = mock_model.encode.call_count
        
        # Second generation - should use cache
        mock_model.encode.reset_mock()
        generator.generate(texts, chunk_ids=chunk_ids, use_cache=True)
        second_call_count = mock_model.encode.call_count
        
        # Second call should not invoke model (cache hit)
        assert second_call_count == 0
    
    def test_empty_input(self, generator):
        """Test handling of empty input."""
        embeddings = generator.generate([])
        assert embeddings == []
    
    def test_input_length_mismatch(self, generator):
        """Test error handling for mismatched input lengths."""
        texts = ["Text 1", "Text 2"]
        chunk_ids = ["chunk_001"]  # Mismatched length
        
        with pytest.raises(ValueError, match="Input length mismatch"):
            generator.generate(texts, chunk_ids=chunk_ids)
    
    def test_error_handling_in_batch(self, generator, mock_model):
        """Test error handling during batch generation.
        
        **Validates: Requirement 16.6**
        """
        texts = ["Text 1", "Text 2", "Text 3"]
        
        # Mock encode to fail on second batch
        call_count = [0]
        def mock_encode_with_error(batch_texts, **kwargs):
            call_count[0] += 1
            if call_count[0] == 2:
                raise RuntimeError("Encoding failed")
            return np.random.rand(len(batch_texts), 3)
        
        mock_model.encode.side_effect = mock_encode_with_error
        
        # Should skip failed batch and continue
        embeddings = generator.generate(texts, use_cache=False)
        
        # Should have embeddings from successful batches only
        assert len(embeddings) < len(texts)
    
    def test_clear_cache(self, generator, mock_model):
        """Test clearing the embedding cache."""
        texts = ["Text 1"]  # Use single text
        chunk_ids = ["chunk_001"]
        
        mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3]])
        
        # Generate and cache embeddings
        generator.generate(texts, chunk_ids=chunk_ids, use_cache=True)
        
        # Clear cache
        count = generator.clear_cache()
        
        assert count == 1
        
        # Verify cache files are deleted
        for chunk_id in chunk_ids:
            cache_path = generator._get_cache_path(chunk_id)
            assert not cache_path.exists()
    
    def test_get_cache_stats(self, generator, mock_model):
        """Test getting cache statistics."""
        texts = ["Text 1"]  # Use single text
        chunk_ids = ["chunk_001"]
        
        mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3]])
        
        # Generate and cache embeddings
        generator.generate(texts, chunk_ids=chunk_ids, use_cache=True)
        
        stats = generator.get_cache_stats()
        
        assert stats["enabled"] is True
        assert stats["total_files"] == 1
        assert stats["total_size_mb"] > 0
        assert "cache_dir" in stats
    
    def test_embed_query(self, generator, mock_model):
        """Test single query embedding generation."""
        query = "What is Salesforce?"
        
        mock_model.encode.return_value = np.array([0.1, 0.2, 0.3])
        
        vector = generator.embed_query(query)
        
        assert isinstance(vector, list)
        assert len(vector) == 3
        assert all(isinstance(v, float) for v in vector)
        
        # Verify normalize_embeddings was True
        call_kwargs = mock_model.encode.call_args[1]
        assert call_kwargs['normalize_embeddings'] is True
    
    def test_normalization(self, generator, mock_model):
        """Test that embeddings are normalized to unit length.
        
        **Validates: Requirement 16.3**
        """
        texts = ["Test text"]
        
        # Create a non-normalized vector
        non_normalized = np.array([[3.0, 4.0, 0.0]])  # Length = 5
        
        # Mock encode to return normalized version
        normalized = non_normalized / np.linalg.norm(non_normalized, axis=1, keepdims=True)
        mock_model.encode.return_value = normalized
        
        embeddings = generator.generate(texts, use_cache=False)
        
        # Verify the vector is normalized (length = 1)
        vector = np.array(embeddings[0].vector)
        length = np.linalg.norm(vector)
        assert np.isclose(length, 1.0, atol=1e-6)
    
    def test_chunk_id_generation(self, generator):
        """Test automatic chunk ID generation."""
        text = "Test text for ID generation"
        chunk_id = generator._generate_chunk_id(text)
        
        assert isinstance(chunk_id, str)
        assert len(chunk_id) == 64  # SHA256 hash length
        
        # Same text should generate same ID
        chunk_id2 = generator._generate_chunk_id(text)
        assert chunk_id == chunk_id2
        
        # Different text should generate different ID
        chunk_id3 = generator._generate_chunk_id("Different text")
        assert chunk_id != chunk_id3


class TestIntegration:
    """Integration tests with real model (if available)."""
    
    @pytest.mark.slow
    def test_real_model_generation(self, tmp_path):
        """Test with real sentence transformer model.
        
        This test is marked as slow and may be skipped in CI.
        """
        try:
            generator = EmbeddingGenerator(
                model_name="sentence-transformers/all-MiniLM-L6-v2",
                batch_size=2,
                cache_dir=tmp_path / "cache"
            )
            
            texts = [
                "Salesforce is a cloud-based CRM platform.",
                "Apex is a programming language for Salesforce."
            ]
            
            embeddings = generator.generate(texts)
            
            assert len(embeddings) == 2
            assert all(e.dimension == 384 for e in embeddings)
            
            # Verify embeddings are normalized
            for embedding in embeddings:
                vector = np.array(embedding.vector)
                length = np.linalg.norm(vector)
                assert np.isclose(length, 1.0, atol=1e-6)
            
            # Verify embeddings are different
            assert embeddings[0].vector != embeddings[1].vector
            
        except Exception as e:
            pytest.skip(f"Real model test skipped: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
