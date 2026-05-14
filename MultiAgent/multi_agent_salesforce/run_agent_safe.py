import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from core.rag_pipeline import RAGEnhancedPipeline

def print_header():
    print("\n" + "="*80)
    print("RAG-Enhanced Multi-Agent System (Safe Mode)")
    print("="*80)
    print("\nThis system can:")
    print("  1. Analyze Salesforce requirements with RAG context")
    print("  2. Answer questions from your knowledge base")
    print("  3. Track conversation history across sessions")
    print("="*80 + "\n")

def print_menu():
    print("\nWhat would you like to do?")
    print("  1. Analyze a Salesforce requirement (with RAG)")
    print("  2. Ask a question (RAG Q&A)")
    print("  3. View session history")
    print("  4. Check system status")
    print("  5. Exit")
    print()

async def main():
    print_header()
    print("Initializing system...")
    try:
        pipeline = RAGEnhancedPipeline(sf_mode="mock")
        print("System ready!\n")
    except Exception as e:
        print(f"Failed to initialize: {e}")
        return
    
    org_id = "demo_org"
    print(f"\nUsing org: {org_id}")
    
    session_id = None
    
    # Just run status check and exit for now to verify it works
    print("\nChecking system status...")
    from knowledge_base.vector_store.chroma_store import ChromaVectorStore
    try:
        vector_store = ChromaVectorStore()
        doc_count = vector_store.count()
        print(f"Documents in knowledge base: {doc_count}")
    except Exception as e:
        print(f"Error checking status: {e}")
    
    print("\nSystem test complete. Exiting.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Error: {e}")
