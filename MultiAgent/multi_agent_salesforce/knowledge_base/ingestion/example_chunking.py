"""Example usage of the text chunking module.

This script demonstrates how to use the TextChunker to split text into
manageable chunks for embedding generation.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from multi_agent_salesforce.knowledge_base.ingestion.chunking import TextChunker
from multi_agent_salesforce.knowledge_base.ingestion.pdf_parser import PDFParser


def example_basic_chunking():
    """Example: Basic text chunking."""
    print("=" * 60)
    print("Example 1: Basic Text Chunking")
    print("=" * 60)
    
    # Create a chunker with default settings
    chunker = TextChunker()
    
    # Sample text
    text = """
## Introduction to Salesforce

Salesforce is a cloud-based customer relationship management (CRM) platform.
It provides a suite of applications for sales, service, marketing, and more.

## Key Features

Salesforce offers many features including:
- Sales Cloud for managing sales processes
- Service Cloud for customer support
- Marketing Cloud for digital marketing
- Platform for custom app development

## Apex Programming

Apex is Salesforce's proprietary programming language. It is similar to Java
and allows developers to execute flow and transaction control statements on
the Salesforce platform server.

""" * 10  # Repeat to create longer text
    
    # Chunk the text
    chunks = chunker.chunk(text)
    
    print(f"Created {len(chunks)} chunks")
    print()
    
    # Display first few chunks
    for i, chunk in enumerate(chunks[:3]):
        print(f"Chunk {i + 1}:")
        print(f"  Tokens: {chunk.token_count}")
        print(f"  Boundary: {chunk.boundary_type.value}")
        print(f"  Preview: {chunk.text[:100]}...")
        print()
    
    # Get statistics
    stats = chunker.get_chunk_stats(chunks)
    print("Statistics:")
    print(f"  Total chunks: {stats['count']}")
    print(f"  Avg tokens: {stats['avg_tokens']:.0f}")
    print(f"  Min tokens: {stats['min_tokens']}")
    print(f"  Max tokens: {stats['max_tokens']}")
    print(f"  Boundary types: {stats['boundary_types']}")
    print()


def example_pdf_chunking():
    """Example: Chunking PDF content."""
    print("=" * 60)
    print("Example 2: Chunking PDF Content")
    print("=" * 60)
    
    # Note: This example assumes you have a PDF file to test with
    # For demonstration, we'll use sample text instead
    
    # Create parser and chunker
    parser = PDFParser()
    chunker = TextChunker()
    
    # Simulate PDF content
    sample_pdf_text = """
# Salesforce Best Practices Guide

## Chapter 1: Data Modeling

When designing your Salesforce data model, consider the following best practices:

1. Use standard objects whenever possible
2. Create custom objects only when necessary
3. Establish proper relationships between objects
4. Consider data volume and scalability

### Object Relationships

Salesforce supports several types of relationships:
- Lookup relationships
- Master-detail relationships
- Many-to-many relationships via junction objects

## Chapter 2: Security Model

Salesforce provides a comprehensive security model with multiple layers:

### Organization-Level Security
- IP restrictions
- Login hours
- Password policies

### Object-Level Security
- Profiles
- Permission sets
- Object permissions

### Record-Level Security
- Organization-wide defaults
- Role hierarchy
- Sharing rules
- Manual sharing

""" * 5  # Repeat to create longer content
    
    # Chunk the PDF content with metadata
    metadata = {
        "source_file": "salesforce_best_practices.pdf",
        "page_number": 1,
        "doc_type": "documentation"
    }
    
    chunks = chunker.chunk(sample_pdf_text, metadata=metadata)
    
    print(f"Created {len(chunks)} chunks from PDF content")
    print()
    
    # Display chunks with metadata
    for i, chunk in enumerate(chunks[:2]):
        print(f"Chunk {i + 1}:")
        print(f"  Source: {chunk.metadata['source_file']}")
        print(f"  Page: {chunk.metadata['page_number']}")
        print(f"  Tokens: {chunk.token_count}")
        print(f"  Preview: {chunk.text[:80]}...")
        print()


def example_custom_settings():
    """Example: Using custom chunking settings."""
    print("=" * 60)
    print("Example 3: Custom Chunking Settings")
    print("=" * 60)
    
    # Create chunker with custom settings
    # Smaller chunks with more overlap
    chunker = TextChunker(
        min_chunk_tokens=300,
        max_chunk_tokens=600,
        overlap_tokens=150
    )
    
    text = "This is a test sentence. " * 200
    
    chunks = chunker.chunk(text)
    
    print(f"Created {len(chunks)} chunks with custom settings")
    print(f"Settings: 300-600 tokens, 150 token overlap")
    print()
    
    stats = chunker.get_chunk_stats(chunks)
    print("Statistics:")
    print(f"  Avg tokens: {stats['avg_tokens']:.0f}")
    print(f"  Min tokens: {stats['min_tokens']}")
    print(f"  Max tokens: {stats['max_tokens']}")
    print()


def example_batch_chunking():
    """Example: Batch chunking multiple documents."""
    print("=" * 60)
    print("Example 4: Batch Chunking")
    print("=" * 60)
    
    chunker = TextChunker()
    
    # Multiple documents
    documents = [
        "Document 1 content. " * 100,
        "Document 2 content. " * 150,
        "Document 3 content. " * 80
    ]
    
    metadatas = [
        {"doc_id": 1, "title": "Apex Guide"},
        {"doc_id": 2, "title": "LWC Tutorial"},
        {"doc_id": 3, "title": "Flow Builder"}
    ]
    
    # Chunk all documents
    all_chunks = chunker.chunk_batch(documents, metadatas)
    
    print(f"Processed {len(documents)} documents")
    print()
    
    for i, chunks in enumerate(all_chunks):
        print(f"Document {i + 1} ({metadatas[i]['title']}):")
        print(f"  Chunks: {len(chunks)}")
        print(f"  Total tokens: {sum(c.token_count for c in chunks)}")
        print()


if __name__ == "__main__":
    # Run all examples
    example_basic_chunking()
    example_pdf_chunking()
    example_custom_settings()
    example_batch_chunking()
    
    print("=" * 60)
    print("All examples completed!")
    print("=" * 60)
