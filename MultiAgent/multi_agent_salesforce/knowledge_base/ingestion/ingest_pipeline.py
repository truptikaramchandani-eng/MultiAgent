"""Ingestion pipeline orchestrator for knowledge base.

This module provides the main orchestration logic for ingesting documents into
the knowledge base. It coordinates PDF parsing, text chunking, embedding generation,
and vector store operations.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.6, 2.7**
"""

import logging
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from .pdf_parser import PDFParser, PDFParseResult
from .chunking import TextChunker, TextChunk
from .embeddings import EmbeddingGenerator, Embedding
from ..vector_store.chroma_store import ChromaVectorStore, VectorStoreConfig


logger = logging.getLogger(__name__)


@dataclass
class IngestionStats:
    """Statistics from an ingestion operation.
    
    Attributes:
        total_files: Total number of files processed
        successful_files: Number of successfully processed files
        failed_files: Number of failed files
        total_pages: Total pages processed
        total_chunks: Total chunks created
        total_embeddings: Total embeddings generated
        total_stored: Total documents stored in vector DB
        errors: List of error messages
        start_time: When ingestion started
        end_time: When ingestion completed
        duration_seconds: Total duration in seconds
    """
    total_files: int = 0
    successful_files: int = 0
    failed_files: int = 0
    total_pages: int = 0
    total_chunks: int = 0
    total_embeddings: int = 0
    total_stored: int = 0
    errors: List[str] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert stats to dictionary."""
        return {
            "total_files": self.total_files,
            "successful_files": self.successful_files,
            "failed_files": self.failed_files,
            "total_pages": self.total_pages,
            "total_chunks": self.total_chunks,
            "total_embeddings": self.total_embeddings,
            "total_stored": self.total_stored,
            "errors": self.errors,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": self.duration_seconds
        }


@dataclass
class IngestionConfig:
    """Configuration for the ingestion pipeline.
    
    Attributes:
        pdf_dir: Directory containing PDF files to ingest
        use_ocr: Whether to use OCR for image-based PDFs
        min_chunk_tokens: Minimum tokens per chunk
        max_chunk_tokens: Maximum tokens per chunk
        overlap_tokens: Token overlap between chunks
        embedding_model: Sentence transformer model name
        embedding_batch_size: Batch size for embedding generation
        embedding_cache_dir: Directory for embedding cache
        vector_store_config: Configuration for vector store
        stop_on_error: Whether to stop pipeline on first error
    """
    pdf_dir: Path = Path("raw_pdfs")
    use_ocr: bool = True
    min_chunk_tokens: int = 500
    max_chunk_tokens: int = 1000
    overlap_tokens: int = 100
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_batch_size: int = 32
    embedding_cache_dir: Optional[Path] = None
    vector_store_config: Optional[VectorStoreConfig] = None
    stop_on_error: bool = False


class IngestionPipeline:
    """Orchestrator for the complete ingestion pipeline.
    
    This pipeline coordinates:
    1. PDF parsing (text, tables, metadata extraction)
    2. Text chunking (intelligent splitting with overlap)
    3. Embedding generation (sentence transformers)
    4. Vector store storage (ChromaDB)
    
    **Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.6, 2.7**
    """
    
    def __init__(self, config: Optional[IngestionConfig] = None):
        """Initialize the ingestion pipeline.
        
        Args:
            config: Pipeline configuration (uses defaults if not provided)
        """
        self.config = config or IngestionConfig()
        
        # Initialize components
        logger.info("Initializing ingestion pipeline components")
        
        # PDF Parser
        self.pdf_parser = PDFParser(use_ocr=self.config.use_ocr)
        logger.info(f"PDF Parser initialized (OCR: {self.config.use_ocr})")
        
        # Text Chunker
        self.text_chunker = TextChunker(
            min_chunk_tokens=self.config.min_chunk_tokens,
            max_chunk_tokens=self.config.max_chunk_tokens,
            overlap_tokens=self.config.overlap_tokens
        )
        logger.info(
            f"Text Chunker initialized "
            f"({self.config.min_chunk_tokens}-{self.config.max_chunk_tokens} tokens, "
            f"{self.config.overlap_tokens} overlap)"
        )
        
        # Embedding Generator
        self.embedding_generator = EmbeddingGenerator(
            model_name=self.config.embedding_model,
            batch_size=self.config.embedding_batch_size,
            cache_dir=self.config.embedding_cache_dir
        )
        logger.info(
            f"Embedding Generator initialized "
            f"(model: {self.config.embedding_model}, "
            f"batch_size: {self.config.embedding_batch_size})"
        )
        
        # Vector Store
        vector_config = self.config.vector_store_config or VectorStoreConfig()
        self.vector_store = ChromaVectorStore(config=vector_config)
        logger.info(
            f"Vector Store initialized "
            f"(collection: {vector_config.collection_name}, "
            f"count: {self.vector_store.count()})"
        )
        
        logger.info("Ingestion pipeline initialization complete")
    
    def ingest_pdfs(
        self,
        pdf_dir: Optional[Path] = None,
        org_id: Optional[str] = None,
        doc_type: str = "pdf"
    ) -> IngestionStats:
        """Ingest all PDF files from a directory.
        
        **Validates: Requirements 2.1, 2.6, 2.7**
        
        Args:
            pdf_dir: Directory containing PDF files (uses config default if not provided)
            org_id: Optional organization identifier to tag documents
            doc_type: Document type for metadata (default: "pdf")
            
        Returns:
            IngestionStats with results and statistics
        """
        pdf_dir = pdf_dir or self.config.pdf_dir
        
        if not pdf_dir.exists():
            logger.error(f"PDF directory not found: {pdf_dir}")
            raise FileNotFoundError(f"PDF directory not found: {pdf_dir}")
        
        # Find all PDF files
        pdf_files = list(pdf_dir.glob("*.pdf"))
        
        if not pdf_files:
            logger.warning(f"No PDF files found in {pdf_dir}")
            return IngestionStats(
                total_files=0,
                start_time=datetime.now(),
                end_time=datetime.now()
            )
        
        logger.info(f"Found {len(pdf_files)} PDF files in {pdf_dir}")
        
        # Initialize stats
        stats = IngestionStats(
            total_files=len(pdf_files),
            start_time=datetime.now()
        )
        
        # Process each PDF file
        for pdf_file in pdf_files:
            try:
                logger.info(f"Processing: {pdf_file.name}")
                
                # Ingest single PDF
                file_stats = self.ingest_pdf(
                    pdf_path=pdf_file,
                    org_id=org_id,
                    doc_type=doc_type
                )
                
                # Update aggregate stats
                stats.successful_files += file_stats.successful_files
                stats.failed_files += file_stats.failed_files
                stats.total_pages += file_stats.total_pages
                stats.total_chunks += file_stats.total_chunks
                stats.total_embeddings += file_stats.total_embeddings
                stats.total_stored += file_stats.total_stored
                stats.errors.extend(file_stats.errors)
                
                logger.info(
                    f"✓ {pdf_file.name}: {file_stats.total_pages} pages, "
                    f"{file_stats.total_chunks} chunks, "
                    f"{file_stats.total_stored} stored"
                )
                
            except Exception as e:
                # **Validates: Requirement 2.6** (handle errors gracefully)
                error_msg = f"Error processing {pdf_file.name}: {str(e)}"
                logger.error(error_msg, exc_info=True)
                stats.errors.append(error_msg)
                stats.failed_files += 1
                
                if self.config.stop_on_error:
                    logger.error("Stopping pipeline due to error (stop_on_error=True)")
                    break
        
        # Finalize stats
        stats.end_time = datetime.now()
        stats.duration_seconds = (stats.end_time - stats.start_time).total_seconds()
        
        logger.info(
            f"Ingestion complete: {stats.successful_files}/{stats.total_files} files, "
            f"{stats.total_chunks} chunks, {stats.total_stored} stored, "
            f"{stats.duration_seconds:.2f}s"
        )
        
        if stats.errors:
            logger.warning(f"Encountered {len(stats.errors)} errors during ingestion")
        
        return stats
    
    def ingest_pdf(
        self,
        pdf_path: Path,
        org_id: Optional[str] = None,
        doc_type: str = "pdf"
    ) -> IngestionStats:
        """Ingest a single PDF file.
        
        **Validates: Requirements 2.1, 2.2, 2.3, 2.4**
        
        Args:
            pdf_path: Path to PDF file
            org_id: Optional organization identifier
            doc_type: Document type for metadata
            
        Returns:
            IngestionStats with results
        """
        stats = IngestionStats(
            total_files=1,
            start_time=datetime.now()
        )
        
        try:
            # Step 1: Parse PDF
            # **Validates: Requirement 2.1**
            logger.debug(f"Step 1: Parsing PDF {pdf_path.name}")
            parse_result = self.pdf_parser.parse(pdf_path)
            
            if not parse_result.success:
                error_msg = f"Failed to parse {pdf_path.name}: {parse_result.error_message}"
                logger.error(error_msg)
                stats.errors.append(error_msg)
                stats.failed_files = 1
                stats.end_time = datetime.now()
                return stats
            
            stats.total_pages = len(parse_result.pages)
            logger.debug(f"Parsed {stats.total_pages} pages from {pdf_path.name}")
            
            # Step 2: Chunk text from each page
            # **Validates: Requirement 2.2**
            logger.debug(f"Step 2: Chunking text from {stats.total_pages} pages")
            all_chunks = []
            
            for page_num, page_text in enumerate(parse_result.pages, start=1):
                if not page_text.strip():
                    logger.debug(f"Skipping empty page {page_num}")
                    continue
                
                # Create metadata for chunks
                chunk_metadata = {
                    "source_file": pdf_path.name,
                    "page_number": page_num,
                    "doc_type": doc_type,
                    "title": parse_result.metadata.title,
                    "author": parse_result.metadata.author,
                    "timestamp": datetime.now().isoformat()
                }
                
                if org_id:
                    chunk_metadata["org_id"] = org_id
                
                # Chunk the page text
                page_chunks = self.text_chunker.chunk(page_text, metadata=chunk_metadata)
                all_chunks.extend(page_chunks)
            
            # Also chunk tables if present
            for table_idx, table_text in enumerate(parse_result.tables):
                if not table_text.strip():
                    continue
                
                table_metadata = {
                    "source_file": pdf_path.name,
                    "page_number": -1,  # Tables don't have specific page in this context
                    "doc_type": "table",
                    "table_index": table_idx,
                    "title": parse_result.metadata.title,
                    "timestamp": datetime.now().isoformat()
                }
                
                if org_id:
                    table_metadata["org_id"] = org_id
                
                table_chunks = self.text_chunker.chunk(table_text, metadata=table_metadata)
                all_chunks.extend(table_chunks)
            
            stats.total_chunks = len(all_chunks)
            logger.debug(f"Created {stats.total_chunks} chunks")
            
            if not all_chunks:
                logger.warning(f"No chunks created from {pdf_path.name}")
                stats.successful_files = 1
                stats.end_time = datetime.now()
                return stats
            
            # Step 3: Generate embeddings
            # **Validates: Requirement 2.3**
            logger.debug(f"Step 3: Generating embeddings for {stats.total_chunks} chunks")
            
            texts = [chunk.text for chunk in all_chunks]
            chunk_ids = [str(uuid.uuid4()) for _ in all_chunks]
            metadatas = [chunk.metadata for chunk in all_chunks]
            
            embeddings = self.embedding_generator.generate(
                texts=texts,
                chunk_ids=chunk_ids,
                metadatas=metadatas,
                use_cache=True
            )
            
            stats.total_embeddings = len(embeddings)
            logger.debug(f"Generated {stats.total_embeddings} embeddings")
            
            # Step 4: Store in vector database
            # **Validates: Requirement 2.4**
            logger.debug(f"Step 4: Storing {stats.total_embeddings} embeddings in vector store")
            
            ids = [emb.chunk_id for emb in embeddings]
            vectors = [emb.vector for emb in embeddings]
            documents = texts
            store_metadatas = [emb.metadata for emb in embeddings]
            
            self.vector_store.add_batch(
                ids=ids,
                embeddings=vectors,
                documents=documents,
                metadatas=store_metadatas,
                batch_size=100
            )
            
            stats.total_stored = len(embeddings)
            stats.successful_files = 1
            
            logger.info(
                f"Successfully ingested {pdf_path.name}: "
                f"{stats.total_pages} pages → {stats.total_chunks} chunks → "
                f"{stats.total_stored} stored"
            )
            
        except Exception as e:
            error_msg = f"Error ingesting {pdf_path.name}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            stats.errors.append(error_msg)
            stats.failed_files = 1
        
        stats.end_time = datetime.now()
        stats.duration_seconds = (stats.end_time - stats.start_time).total_seconds()
        
        return stats
    
    def ingest_org_metadata(
        self,
        org_id: str,
        metadata: Dict[str, Any],
        doc_type: str = "metadata"
    ) -> IngestionStats:
        """Ingest Salesforce org metadata into the knowledge base.
        
        **Validates: Requirement 2.5**
        
        Args:
            org_id: Organization identifier
            metadata: Salesforce metadata dictionary (objects, fields, etc.)
            doc_type: Document type for metadata (default: "metadata")
            
        Returns:
            IngestionStats with results
        """
        stats = IngestionStats(
            total_files=1,
            start_time=datetime.now()
        )
        
        try:
            logger.info(f"Ingesting metadata for org: {org_id}")
            
            # Convert metadata to text chunks
            text_chunks = self._metadata_to_text(metadata, org_id)
            
            if not text_chunks:
                logger.warning(f"No text chunks generated from metadata for {org_id}")
                stats.successful_files = 1
                stats.end_time = datetime.now()
                return stats
            
            stats.total_chunks = len(text_chunks)
            logger.debug(f"Created {stats.total_chunks} text chunks from metadata")
            
            # Generate embeddings
            texts = [chunk["text"] for chunk in text_chunks]
            chunk_ids = [str(uuid.uuid4()) for _ in text_chunks]
            metadatas = [chunk["metadata"] for chunk in text_chunks]
            
            embeddings = self.embedding_generator.generate(
                texts=texts,
                chunk_ids=chunk_ids,
                metadatas=metadatas,
                use_cache=True
            )
            
            stats.total_embeddings = len(embeddings)
            logger.debug(f"Generated {stats.total_embeddings} embeddings")
            
            # Store in vector database
            ids = [emb.chunk_id for emb in embeddings]
            vectors = [emb.vector for emb in embeddings]
            documents = texts
            store_metadatas = [emb.metadata for emb in embeddings]
            
            self.vector_store.add_batch(
                ids=ids,
                embeddings=vectors,
                documents=documents,
                metadatas=store_metadatas,
                batch_size=100
            )
            
            stats.total_stored = len(embeddings)
            stats.successful_files = 1
            
            logger.info(
                f"Successfully ingested metadata for {org_id}: "
                f"{stats.total_chunks} chunks → {stats.total_stored} stored"
            )
            
        except Exception as e:
            error_msg = f"Error ingesting metadata for {org_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            stats.errors.append(error_msg)
            stats.failed_files = 1
        
        stats.end_time = datetime.now()
        stats.duration_seconds = (stats.end_time - stats.start_time).total_seconds()
        
        return stats
    
    def _metadata_to_text(
        self,
        metadata: Dict[str, Any],
        org_id: str
    ) -> List[Dict[str, Any]]:
        """Convert Salesforce metadata to text chunks.
        
        Args:
            metadata: Salesforce metadata dictionary
            org_id: Organization identifier
            
        Returns:
            List of dictionaries with 'text' and 'metadata' keys
        """
        chunks = []
        timestamp = datetime.now().isoformat()
        
        # Process objects
        if "objects" in metadata:
            for obj_name, obj_data in metadata["objects"].items():
                # Create text description of object
                text_parts = [f"Salesforce Object: {obj_name}"]
                
                if isinstance(obj_data, dict):
                    if "label" in obj_data:
                        text_parts.append(f"Label: {obj_data['label']}")
                    if "description" in obj_data:
                        text_parts.append(f"Description: {obj_data['description']}")
                    
                    # Add fields
                    if "fields" in obj_data:
                        text_parts.append("Fields:")
                        for field_name, field_data in obj_data["fields"].items():
                            if isinstance(field_data, dict):
                                field_type = field_data.get("type", "unknown")
                                field_label = field_data.get("label", field_name)
                                text_parts.append(f"  - {field_name} ({field_type}): {field_label}")
                
                text = "\n".join(text_parts)
                
                chunks.append({
                    "text": text,
                    "metadata": {
                        "org_id": org_id,
                        "doc_type": "metadata",
                        "object_name": obj_name,
                        "timestamp": timestamp
                    }
                })
        
        # Process relationships
        if "relationships" in metadata:
            for rel_name, rel_data in metadata["relationships"].items():
                text_parts = [f"Salesforce Relationship: {rel_name}"]
                
                if isinstance(rel_data, dict):
                    if "from_object" in rel_data:
                        text_parts.append(f"From: {rel_data['from_object']}")
                    if "to_object" in rel_data:
                        text_parts.append(f"To: {rel_data['to_object']}")
                    if "type" in rel_data:
                        text_parts.append(f"Type: {rel_data['type']}")
                
                text = "\n".join(text_parts)
                
                chunks.append({
                    "text": text,
                    "metadata": {
                        "org_id": org_id,
                        "doc_type": "metadata",
                        "relationship_name": rel_name,
                        "timestamp": timestamp
                    }
                })
        
        return chunks
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the ingestion pipeline components.
        
        Returns:
            Dictionary with component statistics
        """
        return {
            "vector_store": self.vector_store.get_stats(),
            "embedding_cache": self.embedding_generator.get_cache_stats(),
            "config": {
                "pdf_dir": str(self.config.pdf_dir),
                "use_ocr": self.config.use_ocr,
                "chunk_size": f"{self.config.min_chunk_tokens}-{self.config.max_chunk_tokens}",
                "overlap": self.config.overlap_tokens,
                "embedding_model": self.config.embedding_model,
                "batch_size": self.config.embedding_batch_size
            }
        }
    
    def clear_cache(self) -> Dict[str, int]:
        """Clear all caches (embeddings).
        
        Returns:
            Dictionary with count of cleared items
        """
        embedding_cache_cleared = self.embedding_generator.clear_cache()
        
        logger.info(f"Cleared {embedding_cache_cleared} cached embeddings")
        
        return {
            "embedding_cache_cleared": embedding_cache_cleared
        }
    
    def reset_vector_store(self) -> None:
        """Reset the vector store (delete all documents).
        
        Warning: This operation is irreversible!
        """
        logger.warning("Resetting vector store - all documents will be deleted!")
        self.vector_store.reset()
        logger.info("Vector store reset complete")
