"""Unit tests for RAG Engine.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
"""

import pytest
import asyncio
from pathlib import Path
import tempfile
import shutil

from .rag_engine import RAGEngine, RAGEngineConfig, RetrievalResult
from ..vector_store.chroma_store import ChromaVectorStore, VectorStoreConfig
from ..ingestion.embeddings import EmbeddingGenerator


@pytest.fixture
def temp_dirs():
    """Create temporary directories for testing."""
    vector_store_dir = tempfile.mkdtemp()
    embedding_cache_dir = tempfile.mkdtemp()
    
    yield {
        "vector_store": vector_store_dir,
        "embedding_cache": embedding_cache_dir
    }
    
    # Cleanup
    shutil.rmtree(vector_store_dir, ignore_errors=True)
    shutil.rmtree(embedding_cache_dir, ignore_errors=True)


@pytest.fixture
def rag_engine(temp_dirs):
    """Create a RAG Engine instance for testing."""
    config = RAGEngineConfig(
        vector_store_config=VectorStoreConfig(
            persist_directory=temp_dirs["vector_store"],
            allow_reset=True
        ),
        embedding_cache_dir=temp_dirs["embedding_cache"],
        default_top_k=5,
        default_similarity_threshold=0.7
    )
    
    engine = RAGEngine(config=config)
    return engine


@pytest.fixture
def populated_rag_engine(rag_engine):
    """Create a RAG Engine with sample documents."""
    # Sample documents about Salesforce
    documents = [
        "Apex is a strongly typed, object-oriented programming language for Salesforce.",
        "Lightning Web Components (LWC) is a modern framework for building Salesforce UI.",
        "SOQL is the Salesforce Object Query Language used to query data.",
        "Salesforce Flow is a declarative automation tool for building business processes.",
        "Visualforce is a legacy framework for building custom Salesforce pages.",
    ]
    
    # Generate embeddings
    embeddings = rag_engine.embedding_generator.generate(
        texts=documents,
        metadatas=[
            {"source_file": "apex_guide.pdf", "page_number": 1, "org_id": "org1"},
            {"source_file": "lwc_guide.pdf", "page_number": 5, "org_id": "org1"},
            {"source_file": "soql_guide.pdf", "page_number": 10, "org_id": "org2"},
            {"source_file": "flow_guide.pdf", "page_number": 3, "org_id": "org2"},
            {"source_file": "vf_guide.pdf", "page_number": 7, "org_id": "org1"},
        ]
    )
    
    # Add to vector store
    rag_engine.vector_store.add(
        ids=[emb.chunk_id for emb in embeddings],
        embeddings=[emb.vector for emb in embeddings],
        documents=documents,
        metadatas=[emb.metadata for emb in embeddings]
    )
    
    return rag_engine


class TestRAGEngineInitialization:
    """Test RAG Engine initialization."""
    
    def test_initialization_with_defaults(self, temp_dirs):
        """Test RAG Engine initializes with default config."""
        config = RAGEngineConfig(
            vector_store_config=VectorStoreConfig(
                persist_directory=temp_dirs["vector_store"]
            )
        )
        engine = RAGEngine(config=config)
        
        assert engine is not None
        assert engine.vector_store is not None
        assert engine.embedding_generator is not None
        assert engine.config.default_top_k == 5
        assert engine.config.default_similarity_threshold == 0.7
    
    def test_initialization_with_custom_config(self, temp_dirs):
        """Test RAG Engine initializes with custom config."""
        config = RAGEngineConfig(
            vector_store_config=VectorStoreConfig(
                persist_directory=temp_dirs["vector_store"]
            ),
            default_top_k=10,
            default_similarity_threshold=0.8
        )
        engine = RAGEngine(config=config)
        
        assert engine.config.default_top_k == 10
        assert engine.config.default_similarity_threshold == 0.8


class TestQueryEmbedding:
    """Test query embedding generation.
    
    **Validates: Requirement 3.1**
    """
    
    @pytest.mark.asyncio
    async def test_embed_query(self, rag_engine):
        """Test generating embedding for a query."""
        query = "What is Apex?"
        embedding = await rag_engine.embed_query(query)
        
        assert embedding is not None
        assert isinstance(embedding, list)
        assert len(embedding) == 384  # all-MiniLM-L6-v2 dimension
        assert all(isinstance(x, float) for x in embedding)
    
    @pytest.mark.asyncio
    async def test_embed_query_normalization(self, rag_engine):
        """Test that query embeddings are normalized."""
        query = "What is Lightning Web Components?"
        embedding = await rag_engine.embed_query(query)
        
        # Check that embedding is normalized (unit length)
        import math
        magnitude = math.sqrt(sum(x * x for x in embedding))
        assert abs(magnitude - 1.0) < 0.01  # Should be close to 1.0


class TestSimilaritySearch:
    """Test similarity search functionality.
    
    **Validates: Requirements 3.2, 3.3**
    """
    
    @pytest.mark.asyncio
    async def test_retrieve_basic(self, populated_rag_engine):
        """Test basic retrieval without filters."""
        query = "Tell me about Apex programming"
        results = await populated_rag_engine.retrieve(query)
        
        assert results is not None
        assert isinstance(results, list)
        assert len(results) > 0
        assert all(isinstance(r, RetrievalResult) for r in results)
    
    @pytest.mark.asyncio
    async def test_retrieve_top_k(self, populated_rag_engine):
        """Test retrieving top-k results."""
        query = "Salesforce development"
        
        # Test with top_k=3
        results = await populated_rag_engine.retrieve(query, top_k=3)
        assert len(results) <= 3
        
        # Test with top_k=2
        results = await populated_rag_engine.retrieve(query, top_k=2)
        assert len(results) <= 2
    
    @pytest.mark.asyncio
    async def test_retrieve_sorted_by_similarity(self, populated_rag_engine):
        """Test that results are sorted by similarity score."""
        query = "What is Apex?"
        results = await populated_rag_engine.retrieve(query, top_k=5)
        
        # Check that results are sorted in descending order
        scores = [r.similarity_score for r in results]
        assert scores == sorted(scores, reverse=True)
    
    @pytest.mark.asyncio
    async def test_retrieve_similarity_scores(self, populated_rag_engine):
        """Test that similarity scores are in valid range."""
        query = "Lightning Web Components"
        results = await populated_rag_engine.retrieve(query)
        
        for result in results:
            assert 0.0 <= result.similarity_score <= 1.0


class TestOrgFiltering:
    """Test org-specific filtering.
    
    **Validates: Requirement 3.4**
    """
    
    @pytest.mark.asyncio
    async def test_retrieve_with_org_filter(self, populated_rag_engine):
        """Test retrieving documents filtered by org_id."""
        query = "Salesforce development"
        
        # Retrieve for org1
        results_org1 = await populated_rag_engine.retrieve(query, org_id="org1")
        
        # All results should be from org1
        for result in results_org1:
            assert result.metadata.get("org_id") == "org1"
    
    @pytest.mark.asyncio
    async def test_retrieve_different_orgs(self, populated_rag_engine):
        """Test that different orgs return different results."""
        query = "Salesforce"
        
        results_org1 = await populated_rag_engine.retrieve(query, org_id="org1", top_k=10)
        results_org2 = await populated_rag_engine.retrieve(query, org_id="org2", top_k=10)
        
        # Extract chunk IDs
        ids_org1 = {r.chunk_id for r in results_org1}
        ids_org2 = {r.chunk_id for r in results_org2}
        
        # Results should be different (no overlap expected for our test data)
        assert ids_org1 != ids_org2
    
    @pytest.mark.asyncio
    async def test_retrieve_without_org_filter(self, populated_rag_engine):
        """Test retrieving documents without org filter returns all orgs."""
        query = "Salesforce"
        
        results = await populated_rag_engine.retrieve(query, top_k=10)
        
        # Should have results from multiple orgs
        org_ids = {r.metadata.get("org_id") for r in results}
        assert len(org_ids) > 1  # Should have both org1 and org2


class TestSimilarityThreshold:
    """Test similarity threshold filtering.
    
    **Validates: Requirements 3.5, 3.6**
    """
    
    @pytest.mark.asyncio
    async def test_retrieve_with_threshold(self, populated_rag_engine):
        """Test that results respect similarity threshold."""
        query = "Apex programming language"
        threshold = 0.8
        
        results = await populated_rag_engine.retrieve(
            query,
            similarity_threshold=threshold
        )
        
        # All results should meet threshold
        for result in results:
            assert result.similarity_score >= threshold
    
    @pytest.mark.asyncio
    async def test_retrieve_no_results_above_threshold(self, populated_rag_engine):
        """Test behavior when no results meet threshold."""
        query = "Java backend development"  # Unrelated to Salesforce
        threshold = 0.9  # Very high threshold
        
        results = await populated_rag_engine.retrieve(
            query,
            similarity_threshold=threshold
        )
        
        # Should return empty list or very few results
        assert len(results) == 0 or all(r.similarity_score >= threshold for r in results)
    
    @pytest.mark.asyncio
    async def test_retrieve_default_threshold(self, populated_rag_engine):
        """Test that default threshold is applied."""
        query = "Salesforce"
        
        # Use default threshold (0.7)
        results = await populated_rag_engine.retrieve(query)
        
        # All results should meet default threshold
        for result in results:
            assert result.similarity_score >= 0.7


class TestRetrievalResults:
    """Test retrieval result structure and content."""
    
    @pytest.mark.asyncio
    async def test_retrieval_result_structure(self, populated_rag_engine):
        """Test that retrieval results have correct structure."""
        query = "What is Apex?"
        results = await populated_rag_engine.retrieve(query, top_k=1)
        
        assert len(results) > 0
        result = results[0]
        
        assert hasattr(result, "chunk_id")
        assert hasattr(result, "content")
        assert hasattr(result, "similarity_score")
        assert hasattr(result, "metadata")
        
        assert isinstance(result.chunk_id, str)
        assert isinstance(result.content, str)
        assert isinstance(result.similarity_score, float)
        assert isinstance(result.metadata, dict)
    
    @pytest.mark.asyncio
    async def test_retrieval_result_metadata(self, populated_rag_engine):
        """Test that retrieval results include metadata."""
        query = "Apex"
        results = await populated_rag_engine.retrieve(query, top_k=1)
        
        assert len(results) > 0
        result = results[0]
        
        # Check that metadata includes expected fields
        assert "source_file" in result.metadata
        assert "page_number" in result.metadata
        assert "org_id" in result.metadata


class TestContextFormatting:
    """Test context formatting for LLM prompts."""
    
    @pytest.mark.asyncio
    async def test_format_context_basic(self, populated_rag_engine):
        """Test basic context formatting."""
        query = "Apex"
        results = await populated_rag_engine.retrieve(query, top_k=2)
        
        context = populated_rag_engine.format_context(results)
        
        assert context is not None
        assert isinstance(context, str)
        assert len(context) > 0
        assert "[Context 1]" in context
    
    @pytest.mark.asyncio
    async def test_format_context_with_metadata(self, populated_rag_engine):
        """Test context formatting includes metadata."""
        query = "Apex"
        results = await populated_rag_engine.retrieve(query, top_k=1)
        
        context = populated_rag_engine.format_context(results, include_metadata=True)
        
        assert "Source:" in context
        assert "Relevance:" in context
        assert "Content:" in context
    
    @pytest.mark.asyncio
    async def test_format_context_without_metadata(self, populated_rag_engine):
        """Test context formatting without metadata."""
        query = "Apex"
        results = await populated_rag_engine.retrieve(query, top_k=1)
        
        context = populated_rag_engine.format_context(results, include_metadata=False)
        
        assert "Content:" in context
        # Should not have metadata fields
        assert "Source:" not in context or "Relevance:" not in context
    
    def test_format_context_empty_results(self, rag_engine):
        """Test formatting empty results."""
        context = rag_engine.format_context([])
        
        assert context == "No relevant context found."
    
    @pytest.mark.asyncio
    async def test_format_context_max_length(self, populated_rag_engine):
        """Test context truncation with max_length."""
        query = "Salesforce"
        results = await populated_rag_engine.retrieve(query, top_k=5)
        
        max_length = 200
        context = populated_rag_engine.format_context(results, max_length=max_length)
        
        assert len(context) <= max_length + 50  # Allow some buffer for truncation message


class TestRAGEngineStats:
    """Test RAG Engine statistics."""
    
    def test_get_stats(self, populated_rag_engine):
        """Test getting RAG Engine statistics."""
        stats = populated_rag_engine.get_stats()
        
        assert stats is not None
        assert "vector_store" in stats
        assert "embedding_cache" in stats
        assert "config" in stats
        
        # Check vector store stats
        assert stats["vector_store"]["total_documents"] == 5
        
        # Check config stats
        assert stats["config"]["default_top_k"] == 5
        assert stats["config"]["default_similarity_threshold"] == 0.7


class TestRAGEngineEdgeCases:
    """Test edge cases and error handling."""
    
    @pytest.mark.asyncio
    async def test_retrieve_empty_query(self, populated_rag_engine):
        """Test retrieval with empty query."""
        # Should handle gracefully (may return low-quality results or error)
        try:
            results = await populated_rag_engine.retrieve("")
            # If it succeeds, results should be a list
            assert isinstance(results, list)
        except Exception:
            # If it fails, that's also acceptable behavior
            pass
    
    @pytest.mark.asyncio
    async def test_retrieve_from_empty_store(self, rag_engine):
        """Test retrieval from empty vector store."""
        query = "Apex"
        results = await rag_engine.retrieve(query)
        
        # Should return empty list
        assert results == []
    
    @pytest.mark.asyncio
    async def test_retrieve_with_invalid_org_id(self, populated_rag_engine):
        """Test retrieval with non-existent org_id."""
        query = "Apex"
        results = await populated_rag_engine.retrieve(query, org_id="nonexistent_org")
        
        # Should return empty list (no documents for this org)
        assert results == []


class TestRAGEnginePerformance:
    """Test RAG Engine performance characteristics.
    
    **Validates: Requirement 3.5** (2 second response time)
    """
    
    @pytest.mark.asyncio
    async def test_retrieve_performance(self, populated_rag_engine):
        """Test that retrieval completes within acceptable time."""
        import time
        
        query = "Salesforce development"
        
        start_time = time.time()
        results = await populated_rag_engine.retrieve(query)
        elapsed_time = time.time() - start_time
        
        # Should complete within 2 seconds (Requirement 3.5)
        assert elapsed_time < 2.0
        assert len(results) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
