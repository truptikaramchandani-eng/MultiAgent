"""Unit tests for the ingestion pipeline orchestrator.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.6, 2.7, 21.1, 21.2**
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from .ingest_pipeline import (
    IngestionPipeline,
    IngestionConfig,
    IngestionStats
)
from .pdf_parser import PDFParseResult, PDFMetadata
from .chunking import TextChunk, BoundaryType
from .embeddings import Embedding
from ..vector_store.chroma_store import VectorStoreConfig


@pytest.fixture
def temp_dirs():
    """Create temporary directories for testing."""
    pdf_dir = Path(tempfile.mkdtemp())
    cache_dir = Path(tempfile.mkdtemp())
    vector_dir = Path(tempfile.mkdtemp())
    
    yield {
        "pdf_dir": pdf_dir,
        "cache_dir": cache_dir,
        "vector_dir": vector_dir
    }
    
    # Cleanup
    shutil.rmtree(pdf_dir, ignore_errors=True)
    shutil.rmtree(cache_dir, ignore_errors=True)
    shutil.rmtree(vector_dir, ignore_errors=True)


@pytest.fixture
def mock_config(temp_dirs):
    """Create a test configuration."""
    return IngestionConfig(
        pdf_dir=temp_dirs["pdf_dir"],
        use_ocr=False,  # Disable OCR for faster tests
        min_chunk_tokens=100,
        max_chunk_tokens=200,
        overlap_tokens=20,
        embedding_cache_dir=temp_dirs["cache_dir"],
        vector_store_config=VectorStoreConfig(
            persist_directory=str(temp_dirs["vector_dir"]),
            collection_name="test_collection",
            allow_reset=True
        ),
        stop_on_error=False
    )


class TestIngestionStats:
    """Test IngestionStats data class."""
    
    def test_stats_initialization(self):
        """Test stats initialization with defaults."""
        stats = IngestionStats()
        
        assert stats.total_files == 0
        assert stats.successful_files == 0
        assert stats.failed_files == 0
        assert stats.total_pages == 0
        assert stats.total_chunks == 0
        assert stats.total_embeddings == 0
        assert stats.total_stored == 0
        assert stats.errors == []
        assert stats.start_time is None
        assert stats.end_time is None
        assert stats.duration_seconds == 0.0
    
    def test_stats_to_dict(self):
        """Test converting stats to dictionary."""
        stats = IngestionStats(
            total_files=5,
            successful_files=4,
            failed_files=1,
            start_time=datetime.now(),
            end_time=datetime.now()
        )
        
        result = stats.to_dict()
        
        assert isinstance(result, dict)
        assert result["total_files"] == 5
        assert result["successful_files"] == 4
        assert result["failed_files"] == 1
        assert "start_time" in result
        assert "end_time" in result


class TestIngestionConfig:
    """Test IngestionConfig data class."""
    
    def test_config_defaults(self):
        """Test config initialization with defaults."""
        config = IngestionConfig()
        
        assert config.pdf_dir == Path("raw_pdfs")
        assert config.use_ocr is True
        assert config.min_chunk_tokens == 500
        assert config.max_chunk_tokens == 1000
        assert config.overlap_tokens == 100
        assert config.embedding_model == "sentence-transformers/all-MiniLM-L6-v2"
        assert config.embedding_batch_size == 32
        assert config.stop_on_error is False
    
    def test_config_custom_values(self, temp_dirs):
        """Test config with custom values."""
        config = IngestionConfig(
            pdf_dir=temp_dirs["pdf_dir"],
            use_ocr=False,
            min_chunk_tokens=300,
            max_chunk_tokens=600,
            overlap_tokens=50
        )
        
        assert config.pdf_dir == temp_dirs["pdf_dir"]
        assert config.use_ocr is False
        assert config.min_chunk_tokens == 300
        assert config.max_chunk_tokens == 600
        assert config.overlap_tokens == 50


class TestIngestionPipeline:
    """Test IngestionPipeline orchestrator."""
    
    def test_pipeline_initialization(self, mock_config):
        """Test pipeline initialization with config.
        
        **Validates: Requirement 21.1** (unit tests for core components)
        """
        pipeline = IngestionPipeline(config=mock_config)
        
        assert pipeline.config == mock_config
        assert pipeline.pdf_parser is not None
        assert pipeline.text_chunker is not None
        assert pipeline.embedding_generator is not None
        assert pipeline.vector_store is not None
    
    def test_pipeline_default_initialization(self):
        """Test pipeline initialization with default config."""
        with patch('multi_agent_salesforce.knowledge_base.ingestion.ingest_pipeline.ChromaVectorStore'):
            pipeline = IngestionPipeline()
            
            assert pipeline.config is not None
            assert isinstance(pipeline.config, IngestionConfig)
    
    @patch('multi_agent_salesforce.knowledge_base.ingestion.ingest_pipeline.IngestionPipeline.ingest_pdf')
    def test_ingest_pdfs_empty_directory(self, mock_ingest_pdf, mock_config):
        """Test ingesting from empty directory.
        
        **Validates: Requirement 2.6** (error handling)
        """
        pipeline = IngestionPipeline(config=mock_config)
        
        # Empty directory
        stats = pipeline.ingest_pdfs()
        
        assert stats.total_files == 0
        assert stats.successful_files == 0
        assert stats.failed_files == 0
        assert mock_ingest_pdf.call_count == 0
    
    @patch('multi_agent_salesforce.knowledge_base.ingestion.ingest_pipeline.IngestionPipeline.ingest_pdf')
    def test_ingest_pdfs_with_files(self, mock_ingest_pdf, mock_config, temp_dirs):
        """Test ingesting PDFs from directory.
        
        **Validates: Requirements 2.1, 21.2** (PDF ingestion, integration tests)
        """
        # Create test PDF files
        pdf_dir = temp_dirs["pdf_dir"]
        (pdf_dir / "test1.pdf").touch()
        (pdf_dir / "test2.pdf").touch()
        
        # Mock ingest_pdf to return success stats
        mock_stats = IngestionStats(
            total_files=1,
            successful_files=1,
            total_pages=5,
            total_chunks=10,
            total_stored=10
        )
        mock_ingest_pdf.return_value = mock_stats
        
        pipeline = IngestionPipeline(config=mock_config)
        stats = pipeline.ingest_pdfs()
        
        assert stats.total_files == 2
        assert stats.successful_files == 2
        assert stats.total_pages == 10  # 5 * 2
        assert stats.total_chunks == 20  # 10 * 2
        assert mock_ingest_pdf.call_count == 2
    
    @patch('multi_agent_salesforce.knowledge_base.ingestion.ingest_pipeline.IngestionPipeline.ingest_pdf')
    def test_ingest_pdfs_with_errors(self, mock_ingest_pdf, mock_config, temp_dirs):
        """Test error handling during batch ingestion.
        
        **Validates: Requirement 2.6** (error handling without stopping)
        """
        # Create test PDF files
        pdf_dir = temp_dirs["pdf_dir"]
        (pdf_dir / "test1.pdf").touch()
        (pdf_dir / "test2.pdf").touch()
        
        # Mock ingest_pdf to fail on first file, succeed on second
        def side_effect(pdf_path, **kwargs):
            if "test1" in str(pdf_path):
                raise Exception("Test error")
            return IngestionStats(
                total_files=1,
                successful_files=1,
                total_chunks=5,
                total_stored=5
            )
        
        mock_ingest_pdf.side_effect = side_effect
        
        pipeline = IngestionPipeline(config=mock_config)
        stats = pipeline.ingest_pdfs()
        
        assert stats.total_files == 2
        assert stats.successful_files == 1
        assert stats.failed_files == 1
        assert len(stats.errors) == 1
        assert "test1.pdf" in stats.errors[0]
    
    def test_ingest_pdf_success(self, mock_config):
        """Test successful single PDF ingestion.
        
        **Validates: Requirements 2.1, 2.2, 2.3, 2.4** (complete pipeline)
        """
        pipeline = IngestionPipeline(config=mock_config)
        
        # Create a test PDF file
        test_pdf = mock_config.pdf_dir / "test.pdf"
        test_pdf.write_text("dummy pdf content")
        
        # Mock the PDF parser
        mock_parse_result = PDFParseResult(
            pages=["Page 1 content with enough text to create chunks"],
            metadata=PDFMetadata(title="Test PDF", page_count=1),
            tables=[],
            success=True
        )
        
        with patch.object(pipeline.pdf_parser, 'parse', return_value=mock_parse_result):
            stats = pipeline.ingest_pdf(test_pdf, org_id="test_org")
        
        assert stats.total_files == 1
        assert stats.successful_files == 1
        assert stats.total_pages == 1
        assert stats.total_chunks > 0
        assert stats.total_stored > 0
        assert len(stats.errors) == 0
    
    def test_ingest_pdf_parse_failure(self, mock_config):
        """Test handling of PDF parse failure.
        
        **Validates: Requirement 2.6** (error handling)
        """
        pipeline = IngestionPipeline(config=mock_config)
        
        test_pdf = mock_config.pdf_dir / "test.pdf"
        test_pdf.write_text("dummy pdf content")
        
        # Mock parse failure
        mock_parse_result = PDFParseResult(
            pages=[],
            metadata=PDFMetadata(),
            tables=[],
            success=False,
            error_message="Parse error"
        )
        
        with patch.object(pipeline.pdf_parser, 'parse', return_value=mock_parse_result):
            stats = pipeline.ingest_pdf(test_pdf)
        
        assert stats.total_files == 1
        assert stats.successful_files == 0
        assert stats.failed_files == 1
        assert len(stats.errors) == 1
        assert "Parse error" in stats.errors[0]
    
    def test_ingest_pdf_with_tables(self, mock_config):
        """Test PDF ingestion with tables.
        
        **Validates: Requirement 15.2** (table extraction)
        """
        pipeline = IngestionPipeline(config=mock_config)
        
        test_pdf = mock_config.pdf_dir / "test.pdf"
        test_pdf.write_text("dummy pdf content")
        
        # Mock parse result with tables
        mock_parse_result = PDFParseResult(
            pages=["Page content"],
            metadata=PDFMetadata(title="Test", page_count=1),
            tables=["Table 1 content with data"],
            success=True
        )
        
        with patch.object(pipeline.pdf_parser, 'parse', return_value=mock_parse_result):
            stats = pipeline.ingest_pdf(test_pdf)
        
        assert stats.successful_files == 1
        assert stats.total_chunks > 0  # Should include table chunks
    
    def test_ingest_org_metadata(self, mock_config):
        """Test org metadata ingestion.
        
        **Validates: Requirement 2.5** (metadata ingestion)
        """
        pipeline = IngestionPipeline(config=mock_config)
        
        metadata = {
            "objects": {
                "Account": {
                    "label": "Account",
                    "description": "Business account",
                    "fields": {
                        "Name": {"type": "string", "label": "Account Name"}
                    }
                }
            }
        }
        
        stats = pipeline.ingest_org_metadata(
            org_id="test_org",
            metadata=metadata
        )
        
        assert stats.total_files == 1
        assert stats.successful_files == 1
        assert stats.total_chunks > 0
        assert stats.total_stored > 0
    
    def test_ingest_org_metadata_empty(self, mock_config):
        """Test org metadata ingestion with empty metadata."""
        pipeline = IngestionPipeline(config=mock_config)
        
        stats = pipeline.ingest_org_metadata(
            org_id="test_org",
            metadata={}
        )
        
        assert stats.successful_files == 1
        assert stats.total_chunks == 0
        assert stats.total_stored == 0
    
    def test_metadata_to_text_objects(self, mock_config):
        """Test converting objects metadata to text."""
        pipeline = IngestionPipeline(config=mock_config)
        
        metadata = {
            "objects": {
                "Contact": {
                    "label": "Contact",
                    "description": "Person",
                    "fields": {
                        "Email": {"type": "email", "label": "Email Address"}
                    }
                }
            }
        }
        
        chunks = pipeline._metadata_to_text(metadata, "org_001")
        
        assert len(chunks) > 0
        assert any("Contact" in chunk["text"] for chunk in chunks)
        assert all(chunk["metadata"]["org_id"] == "org_001" for chunk in chunks)
    
    def test_metadata_to_text_relationships(self, mock_config):
        """Test converting relationships metadata to text."""
        pipeline = IngestionPipeline(config=mock_config)
        
        metadata = {
            "relationships": {
                "Account_Contacts": {
                    "from_object": "Account",
                    "to_object": "Contact",
                    "type": "one-to-many"
                }
            }
        }
        
        chunks = pipeline._metadata_to_text(metadata, "org_001")
        
        assert len(chunks) > 0
        assert any("Account_Contacts" in chunk["text"] for chunk in chunks)
    
    def test_get_stats(self, mock_config):
        """Test getting pipeline statistics."""
        pipeline = IngestionPipeline(config=mock_config)
        
        stats = pipeline.get_stats()
        
        assert "vector_store" in stats
        assert "embedding_cache" in stats
        assert "config" in stats
        assert stats["config"]["use_ocr"] == mock_config.use_ocr
    
    def test_clear_cache(self, mock_config):
        """Test clearing embedding cache."""
        pipeline = IngestionPipeline(config=mock_config)
        
        result = pipeline.clear_cache()
        
        assert "embedding_cache_cleared" in result
        assert isinstance(result["embedding_cache_cleared"], int)
    
    def test_reset_vector_store(self, mock_config):
        """Test resetting vector store."""
        pipeline = IngestionPipeline(config=mock_config)
        
        # Should not raise exception (allow_reset=True in mock_config)
        pipeline.reset_vector_store()
        
        # Verify store is empty
        assert pipeline.vector_store.count() == 0
    
    def test_stop_on_error_true(self, mock_config, temp_dirs):
        """Test stop_on_error=True behavior."""
        mock_config.stop_on_error = True
        
        # Create test PDF files
        pdf_dir = temp_dirs["pdf_dir"]
        (pdf_dir / "test1.pdf").touch()
        (pdf_dir / "test2.pdf").touch()
        
        pipeline = IngestionPipeline(config=mock_config)
        
        # Mock ingest_pdf to fail on first file
        with patch.object(pipeline, 'ingest_pdf', side_effect=Exception("Test error")):
            stats = pipeline.ingest_pdfs()
        
        # Should stop after first error
        assert stats.failed_files == 1
        assert len(stats.errors) == 1


class TestIngestionPipelineIntegration:
    """Integration tests for the complete pipeline.
    
    **Validates: Requirement 21.2** (integration tests)
    """
    
    def test_end_to_end_pdf_ingestion(self, mock_config, temp_dirs):
        """Test complete end-to-end PDF ingestion."""
        # Create a simple test PDF (just a text file for testing)
        test_pdf = temp_dirs["pdf_dir"] / "test.pdf"
        test_pdf.write_text("Test PDF content")
        
        pipeline = IngestionPipeline(config=mock_config)
        
        # Mock PDF parser to return valid result
        mock_result = PDFParseResult(
            pages=["This is test content for the PDF ingestion pipeline. " * 20],
            metadata=PDFMetadata(title="Test", page_count=1),
            tables=[],
            success=True
        )
        
        with patch.object(pipeline.pdf_parser, 'parse', return_value=mock_result):
            stats = pipeline.ingest_pdfs(org_id="test_org")
        
        assert stats.successful_files == 1
        assert stats.total_chunks > 0
        assert stats.total_stored > 0
        assert pipeline.vector_store.count() > 0
    
    def test_end_to_end_metadata_ingestion(self, mock_config):
        """Test complete end-to-end metadata ingestion."""
        pipeline = IngestionPipeline(config=mock_config)
        
        metadata = {
            "objects": {
                "CustomObject__c": {
                    "label": "Custom Object",
                    "fields": {
                        "Field1__c": {"type": "string", "label": "Field 1"}
                    }
                }
            }
        }
        
        stats = pipeline.ingest_org_metadata("test_org", metadata)
        
        assert stats.successful_files == 1
        assert stats.total_stored > 0
        assert pipeline.vector_store.count() > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
