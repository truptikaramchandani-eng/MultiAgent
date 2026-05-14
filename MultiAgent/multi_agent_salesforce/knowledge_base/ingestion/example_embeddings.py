"""Example usage of the embedding generation module.

This script demonstrates how to use the EmbeddingGenerator to create
embeddings from text chunks with batch processing and caching.
"""

import logging
from pathlib import Path
from embeddings import EmbeddingGenerator
from chunking import TextChunker


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def example_basic_usage():
    """Example 1: Basic embedding generation."""
    print("\n" + "="*80)
    print("Example 1: Basic Embedding Generation")
    print("="*80)
    
    # Initialize the generator
    generator = EmbeddingGenerator(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        batch_size=32
    )
    
    # Sample texts
    texts = [
        "Salesforce is a cloud-based CRM platform.",
        "Apex is a strongly-typed programming language.",
        "Lightning Web Components use modern JavaScript."
    ]
    
    # Generate embeddings
    embeddings = generator.generate(texts)
    
    # Display results
    print(f"\nGenerated {len(embeddings)} embeddings:")
    for i, embedding in enumerate(embeddings):
        print(f"\nEmbedding {i+1}:")
        print(f"  Chunk ID: {embedding.chunk_id[:16]}...")
        print(f"  Dimension: {embedding.dimension}")
        print(f"  Model: {embedding.model_name}")
        print(f"  Vector (first 5): {embedding.vector[:5]}")


def example_with_caching():
    """Example 2: Embedding generation with caching."""
    print("\n" + "="*80)
    print("Example 2: Embedding Generation with Caching")
    print("="*80)
    
    # Initialize generator with cache
    cache_dir = Path("./embedding_cache")
    generator = EmbeddingGenerator(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        batch_size=32,
        cache_dir=cache_dir
    )
    
    texts = [
        "Salesforce Flow is a declarative automation tool.",
        "SOQL is Salesforce Object Query Language."
    ]
    
    # First generation (cache miss)
    print("\nFirst generation (cache miss):")
    embeddings1 = generator.generate(texts, use_cache=True)
    print(f"Generated {len(embeddings1)} embeddings")
    
    # Second generation (cache hit)
    print("\nSecond generation (cache hit):")
    embeddings2 = generator.generate(texts, use_cache=True)
    print(f"Retrieved {len(embeddings2)} embeddings from cache")
    
    # Display cache stats
    stats = generator.get_cache_stats()
    print(f"\nCache Statistics:")
    print(f"  Enabled: {stats['enabled']}")
    print(f"  Total files: {stats['total_files']}")
    print(f"  Total size: {stats['total_size_mb']:.2f} MB")
    
    # Clean up
    generator.clear_cache()
    cache_dir.rmdir()


def example_with_metadata():
    """Example 3: Embedding generation with metadata."""
    print("\n" + "="*80)
    print("Example 3: Embedding Generation with Metadata")
    print("="*80)
    
    generator = EmbeddingGenerator(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        batch_size=32
    )
    
    texts = [
        "Salesforce Sales Cloud helps manage customer relationships.",
        "Service Cloud provides customer service solutions."
    ]
    
    metadatas = [
        {"source": "sales_cloud_guide.pdf", "page": 1, "org_id": "org_001"},
        {"source": "service_cloud_guide.pdf", "page": 5, "org_id": "org_001"}
    ]
    
    embeddings = generator.generate(texts, metadatas=metadatas)
    
    print(f"\nGenerated {len(embeddings)} embeddings with metadata:")
    for i, embedding in enumerate(embeddings):
        print(f"\nEmbedding {i+1}:")
        print(f"  Metadata: {embedding.metadata}")


def example_batch_processing():
    """Example 4: Batch processing with custom batch size."""
    print("\n" + "="*80)
    print("Example 4: Batch Processing")
    print("="*80)
    
    # Initialize with small batch size for demonstration
    generator = EmbeddingGenerator(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        batch_size=2  # Small batch size
    )
    
    # Generate multiple texts
    texts = [
        f"Salesforce feature description number {i}"
        for i in range(10)
    ]
    
    print(f"\nProcessing {len(texts)} texts in batches of {generator.batch_size}:")
    embeddings = generator.generate(texts)
    
    print(f"Generated {len(embeddings)} embeddings")
    print(f"Expected batches: {(len(texts) + generator.batch_size - 1) // generator.batch_size}")


def example_with_chunking():
    """Example 5: Complete pipeline with chunking and embedding."""
    print("\n" + "="*80)
    print("Example 5: Complete Pipeline (Chunking + Embedding)")
    print("="*80)
    
    # Sample document text
    document_text = """
    # Salesforce Platform Overview
    
    Salesforce is a comprehensive cloud-based platform that provides customer 
    relationship management (CRM) services. The platform includes various clouds
    such as Sales Cloud, Service Cloud, and Marketing Cloud.
    
    ## Development Tools
    
    Salesforce provides multiple development tools including Apex, a strongly-typed
    programming language, and Lightning Web Components (LWC) for building modern
    user interfaces. Developers can also use Salesforce Flow for declarative
    automation.
    
    ## Data Management
    
    The platform uses a multi-tenant architecture with a powerful query language
    called SOQL (Salesforce Object Query Language). Data is organized into
    standard and custom objects with relationships between them.
    """
    
    # Step 1: Chunk the text
    print("\nStep 1: Chunking text...")
    chunker = TextChunker(
        min_chunk_tokens=50,
        max_chunk_tokens=100,
        overlap_tokens=20
    )
    
    chunks = chunker.chunk(
        document_text,
        metadata={"source": "salesforce_overview.pdf", "page": 1}
    )
    
    print(f"Created {len(chunks)} chunks")
    
    # Step 2: Generate embeddings
    print("\nStep 2: Generating embeddings...")
    generator = EmbeddingGenerator(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        batch_size=32
    )
    
    # Extract text and metadata from chunks
    texts = [chunk.text for chunk in chunks]
    metadatas = [chunk.metadata for chunk in chunks]
    
    embeddings = generator.generate(texts, metadatas=metadatas)
    
    print(f"Generated {len(embeddings)} embeddings")
    
    # Display results
    print("\nResults:")
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        print(f"\nChunk {i+1}:")
        print(f"  Tokens: {chunk.token_count}")
        print(f"  Boundary: {chunk.boundary_type.value}")
        print(f"  Embedding dimension: {embedding.dimension}")
        print(f"  Text preview: {chunk.text[:80]}...")


def example_query_embedding():
    """Example 6: Generate embedding for a search query."""
    print("\n" + "="*80)
    print("Example 6: Query Embedding Generation")
    print("="*80)
    
    generator = EmbeddingGenerator(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    
    # Generate embedding for a search query
    query = "How do I create a custom object in Salesforce?"
    
    print(f"\nQuery: {query}")
    vector = generator.embed_query(query)
    
    print(f"Generated query embedding:")
    print(f"  Dimension: {len(vector)}")
    print(f"  Vector (first 10): {vector[:10]}")
    
    # Verify normalization
    import numpy as np
    length = np.linalg.norm(vector)
    print(f"  Vector length (should be ~1.0): {length:.6f}")


def main():
    """Run all examples."""
    print("\n" + "="*80)
    print("EMBEDDING GENERATION MODULE - EXAMPLE USAGE")
    print("="*80)
    
    try:
        # Run examples
        example_basic_usage()
        example_with_caching()
        example_with_metadata()
        example_batch_processing()
        example_with_chunking()
        example_query_embedding()
        
        print("\n" + "="*80)
        print("All examples completed successfully!")
        print("="*80 + "\n")
        
    except Exception as e:
        logger.error(f"Error running examples: {e}", exc_info=True)
        print(f"\nError: {e}")
        print("Note: Make sure sentence-transformers is installed:")
        print("  pip install sentence-transformers")


if __name__ == "__main__":
    main()
