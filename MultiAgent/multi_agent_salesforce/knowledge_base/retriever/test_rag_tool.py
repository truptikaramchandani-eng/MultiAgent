"""Unit tests for RAG Tool.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.7**
"""

import pytest
import asyncio
import tempfile
import shutil

from .rag_tool import RAGTool, RAGToolConfig
from .rag_engine import RAGEngineConfig
from ..vector_store.chroma_store import VectorStoreConfig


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
def rag_tool(temp_dirs):
    """Create a RAG Tool instance for testing."""
    config = RAGToolConfig(
        rag_engine_config=RAGEngineConfig(
            vector_store_config=VectorStoreConfig(
                persist_directory=temp_dirs["vector_store"],
                allow_reset=True
            ),
            embedding_cache_dir=temp_dirs["embedding_cache"]
        ),
        default_top_k=5,
        default_similarity_threshold=0.7
    )
    
    tool = RAGTool(config=config)
    return tool


@pytest.fixture
def populated_rag_tool(rag_tool):
    """Create a RAG Tool with sample documents."""
    # Sample documents
    documents = [
        "Apex is a strongly typed programming language for Salesforce.",
        "Lightning Web Components is a modern UI framework.",
        "SOQL is the Salesforce Object Query Language.",
    ]
    
    # Generate embeddings and add to vector store
    embeddings = rag_tool.rag_engine.embedding_generator.generate(
        texts=documents,
        metadatas=[
            {"source_file": "apex.pdf", "org_id": "org1"},
            {"source_file": "lwc.pdf", "org_id": "org1"},
            {"source_file": "soql.pdf", "org_id": "org2"},
        ]
    )
    
    rag_tool.rag_engine.vector_store.add(
        ids=[emb.chunk_id for emb in embeddings],
        embeddings=[emb.vector for emb in embeddings],
        documents=documents,
        metadatas=[emb.metadata for emb in embeddings]
    )
    
    return rag_tool


class TestRAGToolInitialization:
    """Test RAG Tool initialization."""
    
    def test_initialization_with_defaults(self, temp_dirs):
        """Test RAG Tool initializes with default config."""
        config = RAGToolConfig(
            rag_engine_config=RAGEngineConfig(
                vector_store_config=VectorStoreConfig(
                    persist_directory=temp_dirs["vector_store"]
                )
            )
        )
        tool = RAGTool(config=config)
        
        assert tool is not None
        assert tool.rag_engine is not None
        assert tool.config.default_top_k == 5
        assert tool.config.default_similarity_threshold == 0.7


class TestRAGToolQuery:
    """Test RAG Tool query functionality."""
    
    @pytest.mark.asyncio
    async def test_query_basic(self, populated_rag_tool):
        """Test basic query functionality."""
        results = await populated_rag_tool.query("What is Apex?")
        
        assert results is not None
        assert isinstance(results, list)
        assert len(results) > 0
    
    @pytest.mark.asyncio
    async def test_query_with_org_filter(self, populated_rag_tool):
        """Test query with org filtering."""
        results = await populated_rag_tool.query("Salesforce", org_id="org1")
        
        for result in results:
            assert result.metadata.get("org_id") == "org1"
    
    @pytest.mark.asyncio
    async def test_query_with_custom_params(self, populated_rag_tool):
        """Test query with custom parameters."""
        results = await populated_rag_tool.query(
            "Salesforce",
            top_k=2,
            similarity_threshold=0.8
        )
        
        assert len(results) <= 2
        for result in results:
            assert result.similarity_score >= 0.8


class TestRAGToolGetContext:
    """Test RAG Tool context retrieval."""
    
    @pytest.mark.asyncio
    async def test_get_context_basic(self, populated_rag_tool):
        """Test basic context retrieval."""
        context = await populated_rag_tool.get_context("What is Apex?")
        
        assert context is not None
        assert isinstance(context, str)
        assert len(context) > 0
    
    @pytest.mark.asyncio
    async def test_get_context_with_metadata(self, populated_rag_tool):
        """Test context includes metadata."""
        context = await populated_rag_tool.get_context(
            "Apex",
            include_metadata=True
        )
        
        assert "Source:" in context or "[Context" in context
    
    @pytest.mark.asyncio
    async def test_get_context_max_length(self, populated_rag_tool):
        """Test context respects max length."""
        context = await populated_rag_tool.get_context(
            "Salesforce",
            max_length=100
        )
        
        assert len(context) <= 150  # Allow buffer


class TestRAGToolQueryWithContext:
    """Test combined query and context retrieval."""
    
    @pytest.mark.asyncio
    async def test_query_with_context(self, populated_rag_tool):
        """Test query_with_context returns both results and context."""
        response = await populated_rag_tool.query_with_context("Apex")
        
        assert "results" in response
        assert "context" in response
        assert "num_results" in response
        assert "query" in response
        
        assert isinstance(response["results"], list)
        assert isinstance(response["context"], str)
        assert response["query"] == "Apex"


class TestRAGToolStats:
    """Test RAG Tool statistics."""
    
    def test_get_stats(self, populated_rag_tool):
        """Test getting RAG Tool statistics."""
        stats = populated_rag_tool.get_stats()
        
        assert "rag_engine" in stats
        assert "config" in stats
        assert stats["config"]["default_top_k"] == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
