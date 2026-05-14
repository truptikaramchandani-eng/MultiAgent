"""Example usage of the ingestion pipeline.

This script demonstrates how to use the IngestionPipeline to ingest PDF documents
and Salesforce metadata into the knowledge base.
"""

import logging
from pathlib import Path

from ingest_pipeline import IngestionPipeline, IngestionConfig
from ..vector_store.chroma_store import VectorStoreConfig


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def example_basic_ingestion():
    """Example: Basic PDF ingestion with default settings."""
    print("\n" + "="*80)
    print("Example 1: Basic PDF Ingestion")
    print("="*80 + "\n")
    
    # Initialize pipeline with default settings
    pipeline = IngestionPipeline()
    
    # Ingest PDFs from default directory (raw_pdfs/)
    stats = pipeline.ingest_pdfs()
    
    # Print results
    print(f"\nIngestion Results:")
    print(f"  Total files: {stats.total_files}")
    print(f"  Successful: {stats.successful_files}")
    print(f"  Failed: {stats.failed_files}")
    print(f"  Total pages: {stats.total_pages}")
    print(f"  Total chunks: {stats.total_chunks}")
    print(f"  Total stored: {stats.total_stored}")
    print(f"  Duration: {stats.duration_seconds:.2f}s")
    
    if stats.errors:
        print(f"\nErrors encountered:")
        for error in stats.errors:
            print(f"  - {error}")


def example_custom_config():
    """Example: Custom configuration for ingestion."""
    print("\n" + "="*80)
    print("Example 2: Custom Configuration")
    print("="*80 + "\n")
    
    # Create custom configuration
    config = IngestionConfig(
        pdf_dir=Path("custom_pdfs"),
        use_ocr=True,
        min_chunk_tokens=300,
        max_chunk_tokens=600,
        overlap_tokens=150,
        embedding_model="sentence-transformers/all-MiniLM-L6-v2",
        embedding_batch_size=64,
        embedding_cache_dir=Path("./embedding_cache"),
        vector_store_config=VectorStoreConfig(
            persist_directory="custom_vector_store",
            collection_name="custom_knowledge"
        ),
        stop_on_error=False
    )
    
    # Initialize pipeline with custom config
    pipeline = IngestionPipeline(config=config)
    
    # Get pipeline stats
    stats = pipeline.get_stats()
    print(f"Pipeline Configuration:")
    print(f"  PDF Directory: {stats['config']['pdf_dir']}")
    print(f"  OCR Enabled: {stats['config']['use_ocr']}")
    print(f"  Chunk Size: {stats['config']['chunk_size']} tokens")
    print(f"  Overlap: {stats['config']['overlap']} tokens")
    print(f"  Embedding Model: {stats['config']['embedding_model']}")
    print(f"  Batch Size: {stats['config']['batch_size']}")
    print(f"\nVector Store:")
    print(f"  Collection: {stats['vector_store']['collection_name']}")
    print(f"  Documents: {stats['vector_store']['total_documents']}")


def example_single_pdf():
    """Example: Ingest a single PDF file."""
    print("\n" + "="*80)
    print("Example 3: Single PDF Ingestion")
    print("="*80 + "\n")
    
    # Initialize pipeline
    pipeline = IngestionPipeline()
    
    # Ingest single PDF with org identifier
    pdf_path = Path("raw_pdfs/salesforce_guide.pdf")
    
    if pdf_path.exists():
        stats = pipeline.ingest_pdf(
            pdf_path=pdf_path,
            org_id="org_001",
            doc_type="documentation"
        )
        
        print(f"Ingested: {pdf_path.name}")
        print(f"  Pages: {stats.total_pages}")
        print(f"  Chunks: {stats.total_chunks}")
        print(f"  Stored: {stats.total_stored}")
        print(f"  Duration: {stats.duration_seconds:.2f}s")
    else:
        print(f"PDF file not found: {pdf_path}")


def example_org_metadata():
    """Example: Ingest Salesforce org metadata."""
    print("\n" + "="*80)
    print("Example 4: Org Metadata Ingestion")
    print("="*80 + "\n")
    
    # Initialize pipeline
    pipeline = IngestionPipeline()
    
    # Sample Salesforce metadata
    metadata = {
        "objects": {
            "Account": {
                "label": "Account",
                "description": "Business account or organization",
                "fields": {
                    "Name": {"type": "string", "label": "Account Name"},
                    "Industry": {"type": "picklist", "label": "Industry"},
                    "AnnualRevenue": {"type": "currency", "label": "Annual Revenue"}
                }
            },
            "Contact": {
                "label": "Contact",
                "description": "Individual person associated with an account",
                "fields": {
                    "FirstName": {"type": "string", "label": "First Name"},
                    "LastName": {"type": "string", "label": "Last Name"},
                    "Email": {"type": "email", "label": "Email"}
                }
            }
        },
        "relationships": {
            "Account_Contacts": {
                "from_object": "Account",
                "to_object": "Contact",
                "type": "one-to-many"
            }
        }
    }
    
    # Ingest metadata
    stats = pipeline.ingest_org_metadata(
        org_id="org_001",
        metadata=metadata,
        doc_type="metadata"
    )
    
    print(f"Ingested metadata for: org_001")
    print(f"  Chunks: {stats.total_chunks}")
    print(f"  Stored: {stats.total_stored}")
    print(f"  Duration: {stats.duration_seconds:.2f}s")


def example_batch_with_org_tags():
    """Example: Batch ingestion with org-specific tagging."""
    print("\n" + "="*80)
    print("Example 5: Batch Ingestion with Org Tags")
    print("="*80 + "\n")
    
    # Initialize pipeline
    pipeline = IngestionPipeline()
    
    # Ingest PDFs for specific org
    stats = pipeline.ingest_pdfs(
        pdf_dir=Path("raw_pdfs"),
        org_id="org_salesforce_prod",
        doc_type="documentation"
    )
    
    print(f"Ingested PDFs for org: org_salesforce_prod")
    print(f"  Files processed: {stats.total_files}")
    print(f"  Successful: {stats.successful_files}")
    print(f"  Total chunks: {stats.total_chunks}")
    print(f"  Total stored: {stats.total_stored}")
    
    # Get vector store stats
    vs_stats = pipeline.vector_store.get_stats()
    print(f"\nVector Store Status:")
    print(f"  Total documents: {vs_stats['total_documents']}")
    print(f"  Collection: {vs_stats['collection_name']}")


def example_error_handling():
    """Example: Error handling and recovery."""
    print("\n" + "="*80)
    print("Example 6: Error Handling")
    print("="*80 + "\n")
    
    # Initialize pipeline with stop_on_error=False (continue on errors)
    config = IngestionConfig(
        pdf_dir=Path("raw_pdfs"),
        stop_on_error=False  # Continue processing even if some files fail
    )
    pipeline = IngestionPipeline(config=config)
    
    # Ingest PDFs (will continue even if some fail)
    stats = pipeline.ingest_pdfs()
    
    print(f"Ingestion Results:")
    print(f"  Total files: {stats.total_files}")
    print(f"  Successful: {stats.successful_files}")
    print(f"  Failed: {stats.failed_files}")
    
    if stats.errors:
        print(f"\nErrors encountered ({len(stats.errors)}):")
        for i, error in enumerate(stats.errors, 1):
            print(f"  {i}. {error}")
    else:
        print("\nNo errors encountered!")


def example_cache_management():
    """Example: Cache management."""
    print("\n" + "="*80)
    print("Example 7: Cache Management")
    print("="*80 + "\n")
    
    # Initialize pipeline with caching enabled
    config = IngestionConfig(
        embedding_cache_dir=Path("./embedding_cache")
    )
    pipeline = IngestionPipeline(config=config)
    
    # Get cache stats
    cache_stats = pipeline.embedding_generator.get_cache_stats()
    print(f"Embedding Cache:")
    print(f"  Enabled: {cache_stats['enabled']}")
    print(f"  Directory: {cache_stats['cache_dir']}")
    print(f"  Cached files: {cache_stats['total_files']}")
    print(f"  Cache size: {cache_stats['total_size_mb']:.2f} MB")
    
    # Clear cache if needed
    if cache_stats['total_files'] > 0:
        print(f"\nClearing cache...")
        cleared = pipeline.clear_cache()
        print(f"  Cleared {cleared['embedding_cache_cleared']} cached embeddings")


def example_complete_workflow():
    """Example: Complete workflow from PDFs to searchable knowledge base."""
    print("\n" + "="*80)
    print("Example 8: Complete Workflow")
    print("="*80 + "\n")
    
    # Step 1: Initialize pipeline
    print("Step 1: Initializing pipeline...")
    config = IngestionConfig(
        pdf_dir=Path("raw_pdfs"),
        use_ocr=True,
        embedding_cache_dir=Path("./embedding_cache")
    )
    pipeline = IngestionPipeline(config=config)
    
    # Step 2: Ingest PDFs
    print("\nStep 2: Ingesting PDF documents...")
    pdf_stats = pipeline.ingest_pdfs(
        org_id="org_001",
        doc_type="documentation"
    )
    print(f"  ✓ Ingested {pdf_stats.successful_files} PDFs")
    print(f"  ✓ Created {pdf_stats.total_chunks} chunks")
    print(f"  ✓ Stored {pdf_stats.total_stored} documents")
    
    # Step 3: Ingest org metadata
    print("\nStep 3: Ingesting org metadata...")
    metadata = {
        "objects": {
            "CustomObject__c": {
                "label": "Custom Object",
                "description": "Custom Salesforce object",
                "fields": {
                    "CustomField__c": {"type": "string", "label": "Custom Field"}
                }
            }
        }
    }
    meta_stats = pipeline.ingest_org_metadata(
        org_id="org_001",
        metadata=metadata
    )
    print(f"  ✓ Ingested metadata: {meta_stats.total_chunks} chunks")
    
    # Step 4: Get final stats
    print("\nStep 4: Final statistics...")
    stats = pipeline.get_stats()
    print(f"  Vector Store: {stats['vector_store']['total_documents']} documents")
    print(f"  Cache: {stats['embedding_cache']['total_files']} cached embeddings")
    
    print("\n✓ Complete workflow finished successfully!")


if __name__ == "__main__":
    # Run examples
    print("\n" + "="*80)
    print("INGESTION PIPELINE EXAMPLES")
    print("="*80)
    
    # Uncomment the examples you want to run:
    
    # example_basic_ingestion()
    # example_custom_config()
    # example_single_pdf()
    # example_org_metadata()
    # example_batch_with_org_tags()
    # example_error_handling()
    # example_cache_management()
    example_complete_workflow()
    
    print("\n" + "="*80)
    print("Examples complete!")
    print("="*80 + "\n")
