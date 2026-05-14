"""Example usage of RAG Engine for retrieval-augmented generation.

This example demonstrates:
1. Initializing the RAG Engine
2. Adding sample documents to the vector store
3. Performing similarity search queries
4. Filtering by org_id
5. Formatting context for LLM prompts
"""

import asyncio
import logging
from pathlib import Path
import tempfile
import shutil

from .rag_engine import RAGEngine, RAGEngineConfig, RetrievalResult
from ..vector_store.chroma_store import VectorStoreConfig
from ..ingestion.embeddings import EmbeddingGenerator


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Main example function."""
    
    # Create temporary directories for this example
    temp_dir = tempfile.mkdtemp()
    vector_store_dir = Path(temp_dir) / "vector_store"
    embedding_cache_dir = Path(temp_dir) / "embedding_cache"
    
    try:
        print("=" * 80)
        print("RAG Engine Example")
        print("=" * 80)
        
        # Step 1: Initialize RAG Engine
        print("\n1. Initializing RAG Engine...")
        config = RAGEngineConfig(
            vector_store_config=VectorStoreConfig(
                persist_directory=str(vector_store_dir),
                allow_reset=True
            ),
            embedding_cache_dir=str(embedding_cache_dir),
            default_top_k=5,
            default_similarity_threshold=0.7
        )
        
        rag_engine = RAGEngine(config=config)
        print(f"   ✓ RAG Engine initialized: {rag_engine}")
        
        # Step 2: Add sample documents
        print("\n2. Adding sample Salesforce documents...")
        
        documents = [
            # Apex documents (org1)
            "Apex is a strongly typed, object-oriented programming language that allows developers to execute flow and transaction control statements on the Salesforce platform server in conjunction with calls to the API.",
            "Apex triggers enable you to perform custom actions before or after events to records in Salesforce, such as insertions, updates, or deletions.",
            "Apex classes are similar to Java classes and can contain variables, methods, and constructors. They support inheritance and interfaces.",
            
            # Lightning Web Components (org1)
            "Lightning Web Components (LWC) is a modern framework for building Salesforce applications using standard web technologies like HTML, CSS, and JavaScript.",
            "LWC components are lightweight and performant, leveraging native browser capabilities and modern JavaScript features.",
            
            # SOQL (org2)
            "SOQL (Salesforce Object Query Language) is used to search your organization's Salesforce data for specific information.",
            "SOQL queries can retrieve data from a single object or from multiple related objects using relationship queries.",
            
            # Flows (org2)
            "Salesforce Flow is a declarative automation tool that allows you to build complex business processes without writing code.",
            "Flow Builder provides a visual interface for creating flows with elements like screens, decisions, and loops.",
            
            # Security (org1)
            "Salesforce provides multiple layers of security including object-level, field-level, and record-level security.",
        ]
        
        metadatas = [
            {"source_file": "apex_guide.pdf", "page_number": 1, "org_id": "org1", "doc_type": "guide"},
            {"source_file": "apex_guide.pdf", "page_number": 15, "org_id": "org1", "doc_type": "guide"},
            {"source_file": "apex_guide.pdf", "page_number": 23, "org_id": "org1", "doc_type": "guide"},
            {"source_file": "lwc_guide.pdf", "page_number": 5, "org_id": "org1", "doc_type": "guide"},
            {"source_file": "lwc_guide.pdf", "page_number": 12, "org_id": "org1", "doc_type": "guide"},
            {"source_file": "soql_guide.pdf", "page_number": 10, "org_id": "org2", "doc_type": "guide"},
            {"source_file": "soql_guide.pdf", "page_number": 25, "org_id": "org2", "doc_type": "guide"},
            {"source_file": "flow_guide.pdf", "page_number": 3, "org_id": "org2", "doc_type": "guide"},
            {"source_file": "flow_guide.pdf", "page_number": 8, "org_id": "org2", "doc_type": "guide"},
            {"source_file": "security_guide.pdf", "page_number": 7, "org_id": "org1", "doc_type": "guide"},
        ]
        
        # Generate embeddings
        embeddings = rag_engine.embedding_generator.generate(
            texts=documents,
            metadatas=metadatas
        )
        
        # Add to vector store
        rag_engine.vector_store.add(
            ids=[emb.chunk_id for emb in embeddings],
            embeddings=[emb.vector for emb in embeddings],
            documents=documents,
            metadatas=[emb.metadata for emb in embeddings]
        )
        
        print(f"   ✓ Added {len(documents)} documents to vector store")
        
        # Step 3: Perform similarity search queries
        print("\n3. Performing similarity search queries...")
        
        queries = [
            "What is Apex and how does it work?",
            "Tell me about Lightning Web Components",
            "How do I query data in Salesforce?",
            "What are Salesforce security features?",
        ]
        
        for query in queries:
            print(f"\n   Query: '{query}'")
            results = await rag_engine.retrieve(query, top_k=3)
            
            print(f"   Found {len(results)} results:")
            for i, result in enumerate(results, 1):
                print(f"      {i}. Score: {result.similarity_score:.3f}")
                print(f"         Source: {result.metadata.get('source_file', 'N/A')}")
                print(f"         Org: {result.metadata.get('org_id', 'N/A')}")
                print(f"         Content: {result.content[:80]}...")
        
        # Step 4: Filter by org_id
        print("\n4. Filtering by org_id...")
        
        query = "Salesforce development"
        
        print(f"\n   Query: '{query}' (org1 only)")
        results_org1 = await rag_engine.retrieve(query, org_id="org1", top_k=3)
        print(f"   Found {len(results_org1)} results for org1:")
        for i, result in enumerate(results_org1, 1):
            print(f"      {i}. {result.metadata.get('source_file', 'N/A')} (score: {result.similarity_score:.3f})")
        
        print(f"\n   Query: '{query}' (org2 only)")
        results_org2 = await rag_engine.retrieve(query, org_id="org2", top_k=3)
        print(f"   Found {len(results_org2)} results for org2:")
        for i, result in enumerate(results_org2, 1):
            print(f"      {i}. {result.metadata.get('source_file', 'N/A')} (score: {result.similarity_score:.3f})")
        
        # Step 5: Format context for LLM prompts
        print("\n5. Formatting context for LLM prompts...")
        
        query = "How do I use Apex triggers?"
        results = await rag_engine.retrieve(query, top_k=2)
        
        print(f"\n   Query: '{query}'")
        print(f"   Retrieved {len(results)} results")
        
        # Format with metadata
        context_with_metadata = rag_engine.format_context(results, include_metadata=True)
        print("\n   Context with metadata:")
        print("   " + "-" * 76)
        print("   " + context_with_metadata.replace("\n", "\n   "))
        print("   " + "-" * 76)
        
        # Format without metadata
        context_without_metadata = rag_engine.format_context(results, include_metadata=False)
        print("\n   Context without metadata:")
        print("   " + "-" * 76)
        print("   " + context_without_metadata.replace("\n", "\n   "))
        print("   " + "-" * 76)
        
        # Step 6: Show statistics
        print("\n6. RAG Engine Statistics...")
        stats = rag_engine.get_stats()
        print(f"   Vector Store:")
        print(f"      - Total documents: {stats['vector_store']['total_documents']}")
        print(f"      - Collection: {stats['vector_store']['collection_name']}")
        print(f"   Embedding Cache:")
        print(f"      - Enabled: {stats['embedding_cache']['enabled']}")
        print(f"      - Total files: {stats['embedding_cache']['total_files']}")
        print(f"   Config:")
        print(f"      - Model: {stats['config']['embedding_model']}")
        print(f"      - Top-k: {stats['config']['default_top_k']}")
        print(f"      - Threshold: {stats['config']['default_similarity_threshold']}")
        
        print("\n" + "=" * 80)
        print("Example completed successfully!")
        print("=" * 80)
        
    finally:
        # Cleanup temporary directory
        print("\nCleaning up temporary files...")
        shutil.rmtree(temp_dir, ignore_errors=True)
        print("Done!")


if __name__ == "__main__":
    asyncio.run(main())
