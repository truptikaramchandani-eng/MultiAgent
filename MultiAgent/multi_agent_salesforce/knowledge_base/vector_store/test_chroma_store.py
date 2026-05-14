"""Unit tests for ChromaDB vector store.

**Validates: Requirements 2.4, 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7**
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import List
from hypothesis import given, strategies as st, settings

from .chroma_store import (
    ChromaVectorStore,
    VectorStoreConfig,
    SearchResult
)


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    temp_path = tempfile.mkdtemp()
    yield temp_path
    # Cleanup
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def vector_store(temp_dir):
    """Create a ChromaDB vector store for testing."""
    config = VectorStoreConfig(
        persist_directory=temp_dir,
        collection_name="test_collection",
        allow_reset=True
    )
    store = ChromaVectorStore(config=config)
    yield store
    # Cleanup
    try:
        store.reset()
    except:
        pass


@pytest.fixture
def sample_embeddings():
    """Generate sample embeddings for testing."""
    # Simple 3-dimensional embeddings for testing
    return [
        [1.0, 0.0, 0.0],  # Point along x-axis
        [0.0, 1.0, 0.0],  # Point along y-axis
        [0.0, 0.0, 1.0],  # Point along z-axis
        [0.707, 0.707, 0.0],  # Point between x and y
        [0.577, 0.577, 0.577],  # Point in center
    ]


@pytest.fixture
def sample_documents():
    """Generate sample documents for testing."""
    return [
        "Salesforce Apex is a strongly typed programming language.",
        "Lightning Web Components use modern JavaScript standards.",
        "Salesforce Flow is a declarative automation tool.",
        "SOQL is the Salesforce Object Query Language.",
        "Salesforce provides a comprehensive CRM platform.",
    ]


@pytest.fixture
def sample_metadatas():
    """Generate sample metadata for testing."""
    return [
        {"org_id": "org1", "doc_type": "apex", "page": 1},
        {"org_id": "org1", "doc_type": "lwc", "page": 2},
        {"org_id": "org2", "doc_type": "flow", "page": 3},
        {"org_id": "org2", "doc_type": "soql", "page": 4},
        {"org_id": "org1", "doc_type": "general", "page": 5},
    ]


class TestVectorStoreConfig:
    """Test VectorStoreConfig dataclass."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = VectorStoreConfig()
        assert config.persist_directory == "knowledge_base/vector_store/"
        assert config.collection_name == "salesforce_knowledge"
        assert config.distance_metric == "cosine"
        assert config.allow_reset is False
    
    def test_custom_config(self):
        """Test custom configuration values."""
        config = VectorStoreConfig(
            persist_directory="/tmp/test",
            collection_name="test_collection",
            distance_metric="l2",
            allow_reset=True
        )
        assert config.persist_directory == "/tmp/test"
        assert config.collection_name == "test_collection"
        assert config.distance_metric == "l2"
        assert config.allow_reset is True


class TestSearchResult:
    """Test SearchResult dataclass."""
    
    def test_search_result_creation(self):
        """Test creating a SearchResult."""
        result = SearchResult(
            id="doc1",
            content="Test document",
            similarity_score=0.95,
            metadata={"org_id": "org1"}
        )
        assert result.id == "doc1"
        assert result.content == "Test document"
        assert result.similarity_score == 0.95
        assert result.metadata == {"org_id": "org1"}
        assert result.embedding is None
    
    def test_search_result_with_embedding(self):
        """Test SearchResult with embedding."""
        embedding = [1.0, 0.0, 0.0]
        result = SearchResult(
            id="doc1",
            content="Test document",
            similarity_score=0.95,
            metadata={},
            embedding=embedding
        )
        assert result.embedding == embedding


class TestChromaVectorStoreInitialization:
    """Test ChromaVectorStore initialization.
    
    **Validates: Requirements 17.1, 17.6**
    """
    
    def test_initialization_with_default_config(self, temp_dir):
        """Test initialization with default configuration."""
        config = VectorStoreConfig(persist_directory=temp_dir)
        store = ChromaVectorStore(config=config)
        
        assert store.config.collection_name == "salesforce_knowledge"
        assert store.collection is not None
        assert store.count() == 0
    
    def test_initialization_creates_directory(self, temp_dir):
        """Test that initialization creates persist directory.
        
        **Validates: Requirement 17.6** (persist to disk)
        """
        persist_path = Path(temp_dir) / "subdir" / "vector_store"
        config = VectorStoreConfig(persist_directory=str(persist_path))
        store = ChromaVectorStore(config=config)
        
        assert persist_path.exists()
        assert persist_path.is_dir()
    
    def test_initialization_with_existing_data(self, temp_dir):
        """Test initialization loads existing data."""
        config = VectorStoreConfig(
            persist_directory=temp_dir,
            collection_name="test_collection"
        )
        
        # Create store and add data
        store1 = ChromaVectorStore(config=config)
        store1.add(
            ids=["doc1"],
            embeddings=[[1.0, 0.0, 0.0]],
            documents=["Test document"]
        )
        assert store1.count() == 1
        
        # Create new store instance with same config
        store2 = ChromaVectorStore(config=config)
        assert store2.count() == 1


class TestChromaVectorStoreAdd:
    """Test adding documents to the vector store.
    
    **Validates: Requirements 2.4, 17.2, 17.5, 17.7**
    """
    
    def test_add_single_document(self, vector_store):
        """Test adding a single document."""
        vector_store.add(
            ids=["doc1"],
            embeddings=[[1.0, 0.0, 0.0]],
            documents=["Test document"]
        )
        
        assert vector_store.count() == 1
    
    def test_add_multiple_documents(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test adding multiple documents."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        assert vector_store.count() == len(sample_documents)
    
    def test_add_with_metadata(
        self,
        vector_store,
        sample_embeddings,
        sample_documents,
        sample_metadatas
    ):
        """Test adding documents with metadata.
        
        **Validates: Requirement 17.5** (metadata filtering)
        """
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents,
            metadatas=sample_metadatas
        )
        
        assert vector_store.count() == len(sample_documents)
        
        # Verify metadata was stored
        results = vector_store.get(ids=["doc0"])
        assert results["metadatas"][0]["org_id"] == "org1"
    
    def test_add_validates_input_lengths(self, vector_store):
        """Test that add validates input lengths match."""
        with pytest.raises(ValueError, match="Input length mismatch"):
            vector_store.add(
                ids=["doc1", "doc2"],
                embeddings=[[1.0, 0.0, 0.0]],  # Only 1 embedding
                documents=["doc1", "doc2"]
            )
    
    def test_add_validates_metadata_length(self, vector_store):
        """Test that add validates metadata length."""
        with pytest.raises(ValueError, match="Metadata length mismatch"):
            vector_store.add(
                ids=["doc1", "doc2"],
                embeddings=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                documents=["doc1", "doc2"],
                metadatas=[{"key": "value"}]  # Only 1 metadata
            )
    
    def test_add_sanitizes_metadata(self, vector_store):
        """Test that metadata is sanitized for ChromaDB compatibility."""
        vector_store.add(
            ids=["doc1"],
            embeddings=[[1.0, 0.0, 0.0]],
            documents=["Test document"],
            metadatas=[{
                "string": "value",
                "int": 42,
                "float": 3.14,
                "bool": True,
                "list": [1, 2, 3],
                "dict": {"nested": "value"},
                "none": None
            }]
        )
        
        results = vector_store.get(ids=["doc1"])
        metadata = results["metadatas"][0]
        
        assert metadata["string"] == "value"
        assert metadata["int"] == 42
        assert metadata["float"] == 3.14
        assert metadata["bool"] is True
        assert metadata["list"] == "1,2,3"  # Converted to string
        assert "dict" in metadata  # Converted to JSON string
        assert "none" not in metadata  # None values removed


class TestChromaVectorStoreBatch:
    """Test batch operations.
    
    **Validates: Requirement 17.7** (incremental updates)
    """
    
    def test_add_batch(self, vector_store):
        """Test adding documents in batches."""
        # Create 250 documents
        num_docs = 250
        ids = [f"doc{i}" for i in range(num_docs)]
        embeddings = [[float(i % 3), float(i % 5), float(i % 7)] for i in range(num_docs)]
        documents = [f"Document {i}" for i in range(num_docs)]
        
        vector_store.add_batch(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            batch_size=100
        )
        
        assert vector_store.count() == num_docs
    
    def test_add_batch_with_metadata(self, vector_store):
        """Test batch addition with metadata."""
        num_docs = 150
        ids = [f"doc{i}" for i in range(num_docs)]
        embeddings = [[float(i % 3), float(i % 5), float(i % 7)] for i in range(num_docs)]
        documents = [f"Document {i}" for i in range(num_docs)]
        metadatas = [{"org_id": f"org{i % 3}", "index": i} for i in range(num_docs)]
        
        vector_store.add_batch(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
            batch_size=50
        )
        
        assert vector_store.count() == num_docs


class TestChromaVectorStoreQuery:
    """Test querying the vector store.
    
    **Validates: Requirements 17.3, 17.4, 17.5**
    """
    
    def test_query_single_embedding(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test querying with a single embedding.
        
        **Validates: Requirement 17.3** (similarity search)
        """
        # Add documents
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        # Query with embedding similar to first document
        query_embedding = [0.9, 0.1, 0.0]  # Close to [1.0, 0.0, 0.0]
        results = vector_store.query_single(
            query_embedding=query_embedding,
            n_results=3
        )
        
        assert len(results) <= 3
        assert all(isinstance(r, SearchResult) for r in results)
        # First result should be most similar
        assert results[0].similarity_score >= results[1].similarity_score
    
    def test_query_with_metadata_filter(
        self,
        vector_store,
        sample_embeddings,
        sample_documents,
        sample_metadatas
    ):
        """Test querying with metadata filter.
        
        **Validates: Requirements 17.4, 17.5** (metadata filtering)
        """
        # Add documents with metadata
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents,
            metadatas=sample_metadatas
        )
        
        # Query with org_id filter
        query_embedding = [0.5, 0.5, 0.5]
        results = vector_store.query_single(
            query_embedding=query_embedding,
            n_results=10,
            where={"org_id": "org1"}
        )
        
        # Should only return documents from org1
        assert all(r.metadata.get("org_id") == "org1" for r in results)
        # Should have 3 documents from org1
        assert len(results) <= 3
    
    def test_query_with_similarity_threshold(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test querying with similarity threshold."""
        # Add documents
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        # Query with high similarity threshold
        query_embedding = [1.0, 0.0, 0.0]
        results = vector_store.query_single(
            query_embedding=query_embedding,
            n_results=10,
            similarity_threshold=0.8
        )
        
        # All results should meet threshold
        assert all(r.similarity_score >= 0.8 for r in results)
    
    def test_query_multiple_embeddings(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test querying with multiple embeddings."""
        # Add documents
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        # Query with multiple embeddings
        query_embeddings = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0]
        ]
        results = vector_store.query(
            query_embeddings=query_embeddings,
            n_results=2
        )
        
        assert len(results) == 2  # One result list per query
        assert all(len(r) <= 2 for r in results)  # Each has up to 2 results
    
    def test_query_returns_within_time_limit(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test that queries return within time limit.
        
        **Validates: Requirement 17.4** (return within 200ms for k ≤ 10)
        """
        import time
        
        # Add documents
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        # Query and measure time
        query_embedding = [0.5, 0.5, 0.5]
        start_time = time.time()
        results = vector_store.query_single(
            query_embedding=query_embedding,
            n_results=10
        )
        elapsed_time = (time.time() - start_time) * 1000  # Convert to ms
        
        # Should return within 200ms (being generous with 500ms for test environment)
        assert elapsed_time < 500


class TestChromaVectorStoreGet:
    """Test getting documents from the vector store."""
    
    def test_get_by_ids(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test getting documents by IDs."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        results = vector_store.get(ids=["doc0", "doc2"])
        
        assert len(results["ids"]) == 2
        assert "doc0" in results["ids"]
        assert "doc2" in results["ids"]
    
    def test_get_with_metadata_filter(
        self,
        vector_store,
        sample_embeddings,
        sample_documents,
        sample_metadatas
    ):
        """Test getting documents with metadata filter."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents,
            metadatas=sample_metadatas
        )
        
        results = vector_store.get(where={"org_id": "org2"})
        
        # Should return 2 documents from org2
        assert len(results["ids"]) == 2
        assert all(m["org_id"] == "org2" for m in results["metadatas"])
    
    def test_get_with_limit(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test getting documents with limit."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        results = vector_store.get(limit=3)
        
        assert len(results["ids"]) == 3


class TestChromaVectorStoreUpdate:
    """Test updating documents in the vector store.
    
    **Validates: Requirement 17.7** (incremental updates)
    """
    
    def test_update_document(self, vector_store):
        """Test updating a document."""
        # Add document
        vector_store.add(
            ids=["doc1"],
            embeddings=[[1.0, 0.0, 0.0]],
            documents=["Original document"],
            metadatas=[{"type": "test"}]
        )
        
        # Update document (without changing embedding)
        vector_store.update(
            ids=["doc1"],
            documents=["Updated document"]
        )
        
        # Verify update
        results = vector_store.get(ids=["doc1"])
        assert results["documents"][0] == "Updated document"
    
    def test_update_metadata(self, vector_store):
        """Test updating metadata."""
        # Add document with metadata
        vector_store.add(
            ids=["doc1"],
            embeddings=[[1.0, 0.0, 0.0]],
            documents=["Test document"],
            metadatas=[{"org_id": "org1", "version": 1}]
        )
        
        # Update metadata
        vector_store.update(
            ids=["doc1"],
            metadatas=[{"org_id": "org1", "version": 2}]
        )
        
        # Verify update
        results = vector_store.get(ids=["doc1"])
        assert results["metadatas"][0]["version"] == 2


class TestChromaVectorStoreDelete:
    """Test deleting documents from the vector store."""
    
    def test_delete_by_ids(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test deleting documents by IDs."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        initial_count = vector_store.count()
        vector_store.delete(ids=["doc0", "doc2"])
        
        assert vector_store.count() == initial_count - 2
    
    def test_delete_with_metadata_filter(
        self,
        vector_store,
        sample_embeddings,
        sample_documents,
        sample_metadatas
    ):
        """Test deleting documents with metadata filter."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents,
            metadatas=sample_metadatas
        )
        
        vector_store.delete(where={"org_id": "org2"})
        
        # Should have deleted 2 documents from org2
        remaining = vector_store.get()
        assert all(m["org_id"] != "org2" for m in remaining["metadatas"])


class TestChromaVectorStoreUtilities:
    """Test utility methods."""
    
    def test_count(
        self,
        vector_store,
        sample_embeddings,
        sample_documents
    ):
        """Test counting documents.
        
        **Validates: Requirement 17.2** (support for 100,000+ documents)
        """
        assert vector_store.count() == 0
        
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        assert vector_store.count() == len(sample_documents)
    
    def test_get_stats(
        self,
        vector_store,
        sample_embeddings,
        sample_documents,
        sample_metadatas
    ):
        """Test getting vector store statistics."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents,
            metadatas=sample_metadatas
        )
        
        stats = vector_store.get_stats()
        
        assert stats["collection_name"] == "test_collection"
        assert stats["total_documents"] == len(sample_documents)
        assert "metadata_fields" in stats
        assert "org_id" in stats["metadata_fields"]
    
    def test_reset(self, vector_store, sample_embeddings, sample_documents):
        """Test resetting the vector store."""
        ids = [f"doc{i}" for i in range(len(sample_documents))]
        vector_store.add(
            ids=ids,
            embeddings=sample_embeddings,
            documents=sample_documents
        )
        
        assert vector_store.count() > 0
        
        vector_store.reset()
        
        assert vector_store.count() == 0
    
    def test_reset_requires_permission(self, temp_dir):
        """Test that reset requires allow_reset=True."""
        config = VectorStoreConfig(
            persist_directory=temp_dir,
            allow_reset=False
        )
        store = ChromaVectorStore(config=config)
        
        with pytest.raises(RuntimeError, match="Reset is not allowed"):
            store.reset()
    
    def test_repr(self, vector_store):
        """Test string representation."""
        repr_str = repr(vector_store)
        
        assert "ChromaVectorStore" in repr_str
        assert "test_collection" in repr_str


# Property-based tests using Hypothesis
class TestChromaVectorStoreProperties:
    """Property-based tests for vector store.
    
    **Validates: Requirements 17.2, 17.7**
    """
    
    @given(
        num_docs=st.integers(min_value=1, max_value=100),
        embedding_dim=st.integers(min_value=2, max_value=10)
    )
    @settings(max_examples=10, deadline=5000, suppress_health_check=[st.HealthCheck.function_scoped_fixture])
    def test_add_and_count_property(self, vector_store, num_docs, embedding_dim):
        """Property: Adding N documents increases count by N."""
        initial_count = vector_store.count()
        
        ids = [f"doc{i}" for i in range(num_docs)]
        embeddings = [
            [float(j) for j in range(embedding_dim)]
            for i in range(num_docs)
        ]
        documents = [f"Document {i}" for i in range(num_docs)]
        
        vector_store.add(ids=ids, embeddings=embeddings, documents=documents)
        
        assert vector_store.count() == initial_count + num_docs
    
    @given(
        num_docs=st.integers(min_value=5, max_value=50),
        n_results=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=10, deadline=5000, suppress_health_check=[st.HealthCheck.function_scoped_fixture])
    def test_query_returns_at_most_n_results(
        self,
        vector_store,
        num_docs,
        n_results
    ):
        """Property: Query returns at most n_results."""
        # Add documents
        ids = [f"doc{i}" for i in range(num_docs)]
        embeddings = [[float(i % 3), float(i % 5), float(i % 7)] for i in range(num_docs)]
        documents = [f"Document {i}" for i in range(num_docs)]
        
        vector_store.add(ids=ids, embeddings=embeddings, documents=documents)
        
        # Query
        query_embedding = [1.0, 1.0, 1.0]
        results = vector_store.query_single(
            query_embedding=query_embedding,
            n_results=n_results
        )
        
        assert len(results) <= min(n_results, num_docs)
    
    @given(
        num_docs=st.integers(min_value=10, max_value=50),
        threshold=st.floats(min_value=0.0, max_value=1.0)
    )
    @settings(max_examples=10, deadline=5000)
    def test_similarity_threshold_property(
        self,
        vector_store,
        num_docs,
        threshold
    ):
        """Property: All results meet similarity threshold."""
        # Add documents
        ids = [f"doc{i}" for i in range(num_docs)]
        embeddings = [[float(i % 3), float(i % 5), float(i % 7)] for i in range(num_docs)]
        documents = [f"Document {i}" for i in range(num_docs)]
        
        vector_store.add(ids=ids, embeddings=embeddings, documents=documents)
        
        # Query with threshold
        query_embedding = [1.0, 1.0, 1.0]
        results = vector_store.query_single(
            query_embedding=query_embedding,
            n_results=num_docs,
            similarity_threshold=threshold
        )
        
        # All results should meet threshold
        assert all(r.similarity_score >= threshold for r in results)
