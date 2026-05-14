"""Knowledge base ingestion module.

This module provides functionality for ingesting documents into the knowledge base,
including PDF parsing, text chunking, embedding generation, and pipeline orchestration.
"""

from .pdf_parser import PDFParser, PDFMetadata, PDFParseResult
from .chunking import TextChunker, TextChunk, BoundaryType
from .embeddings import EmbeddingGenerator, Embedding
from .ingest_pipeline import IngestionPipeline, IngestionConfig, IngestionStats

__all__ = [
    'PDFParser', 
    'PDFMetadata', 
    'PDFParseResult',
    'TextChunker',
    'TextChunk',
    'BoundaryType',
    'EmbeddingGenerator',
    'Embedding',
    'IngestionPipeline',
    'IngestionConfig',
    'IngestionStats'
]
