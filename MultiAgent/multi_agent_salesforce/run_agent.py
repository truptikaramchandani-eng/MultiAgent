"""Simple script to run the RAG-enhanced multi-agent system.

Usage:
    python run_agent.py
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from core.rag_pipeline import RAGEnhancedPipeline


def print_header():
    """Print welcome header."""
    print("\n" + "="*80)
    print("RAG-Enhanced Multi-Agent System")
    print("="*80)
    print("\nThis system can:")
    print("  1. Analyze Salesforce requirements with RAG context")
    print("  2. Answer questions from your knowledge base")
    print("  3. Track conversation history across sessions")
    print("="*80 + "\n")


def print_menu():
    """Print main menu."""
    print("\nWhat would you like to do?")
    print("  1. Analyze a Salesforce requirement (with RAG)")
    print("  2. Ask a question (RAG Q&A)")
    print("  3. View session history")
    print("  4. Check system status")
    print("  5. Exit")
    print()


async def analyze_requirement(pipeline, org_id):
    """Run requirement analysis."""
    print("\n" + "-"*80)
    print("Requirement Analysis")
    print("-"*80)
    
    print("\nEnter your requirement (or 'back' to return):")
    print("Example: Create a Lightning Web Component for account management")
    print()
    
    requirement = input("Requirement: ").strip()
    
    if requirement.lower() == 'back':
        return None
    
    if not requirement:
        print("❌ No requirement entered")
        return None
    
    print("\n⏳ Analyzing requirement with RAG context...")
    print("   (This may take a moment...)")
    
    try:
        result = await pipeline.run_async(
            username="demo@example.com",
            password="demo123",
            raw_text=requirement,
            org_id=org_id,
            use_rag=True,
            stage_callback=lambda msg: print(f"   → {msg}")
        )
        
        print("\n✅ Analysis Complete!")
        print(f"\nSession ID: {result['session_id']}")
        print(f"RAG Enabled: {result['rag_enabled']}")
        
        if result.get('rag_context'):
            print(f"RAG Sources Used: {result['rag_context'].get('num_sources', 0)}")
        
        print("\n📋 Requirement Analysis:")
        req_analysis = result.get('requirement_analysis', {})
        if isinstance(req_analysis, dict):
            for key, value in list(req_analysis.items())[:3]:  # Show first 3 items
                print(f"  • {key}: {str(value)[:100]}...")
        
        print("\n💡 Scope Understanding:")
        scope = result.get('scope_understanding', {})
        if isinstance(scope, dict):
            for key, value in list(scope.items())[:3]:
                print(f"  • {key}: {str(value)[:100]}...")
        
        return result['session_id']
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


async def ask_question(pipeline, org_id, session_id=None):
    """Ask a RAG question."""
    print("\n" + "-"*80)
    print("RAG Q&A")
    print("-"*80)
    
    print("\nAsk a question about Salesforce (or 'back' to return):")
    print("Example: How do I create a custom object?")
    print()
    
    question = input("Question: ").strip()
    
    if question.lower() == 'back':
        return session_id
    
    if not question:
        print("❌ No question entered")
        return session_id
    
    print("\n⏳ Searching knowledge base...")
    
    try:
        response = await pipeline.query_rag(
            query=question,
            org_id=org_id,
            session_id=session_id
        )
        
        print("\n✅ Answer:")
        print("-"*80)
        print(response.get('answer', 'No answer available'))
        print("-"*80)
        
        print(f"\nConfidence: {response.get('confidence', 'unknown')}")
        print(f"Sources: {response.get('num_sources', 0)}")
        
        if response.get('source_details'):
            print("\n📚 Top Sources:")
            for i, source in enumerate(response['source_details'][:3], 1):
                print(f"  {i}. Score: {source['similarity_score']:.3f}")
                print(f"     {source['content_preview'][:100]}...")
        
        return response.get('session_id', session_id)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return session_id


def view_history(pipeline, session_id):
    """View session history."""
    print("\n" + "-"*80)
    print("Session History")
    print("-"*80)
    
    if not session_id:
        print("\n⚠️  No active session. Start by analyzing a requirement or asking a question.")
        return
    
    try:
        history = pipeline.get_session_history(session_id)
        
        if not history['found']:
            print(f"\n⚠️  Session {session_id} not found")
            return
        
        print(f"\nSession: {session_id}")
        print(f"Messages: {history['message_count']}")
        print("\n" + "-"*80)
        
        for i, msg in enumerate(history['messages'], 1):
            role = msg['role'].upper()
            content = msg['content'][:200]
            if len(msg['content']) > 200:
                content += "..."
            
            print(f"\n[{i}] {role}:")
            print(f"    {content}")
        
        print("-"*80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")


def check_status(pipeline):
    """Check system status."""
    print("\n" + "-"*80)
    print("System Status")
    print("-"*80)
    
    try:
        from knowledge_base.vector_store.chroma_store import ChromaVectorStore
        
        vector_store = ChromaVectorStore()
        doc_count = vector_store.count()
        
        print(f"\n📊 Vector Store:")
        print(f"   Documents: {doc_count}")
        
        if doc_count == 0:
            print("\n⚠️  No documents in knowledge base!")
            print("   To add documents:")
            print("   1. Place PDFs in raw_pdfs/ folder")
            print("   2. Run: python -c \"from knowledge_base.ingestion import IngestionPipeline; p=IngestionPipeline(); p.ingest_pdfs(org_id='your_org')\"")
        
        print(f"\n🔧 Components:")
        print(f"   ✓ RAG Engine: Ready")
        print(f"   ✓ Session Manager: Ready")
        print(f"   ✓ Memory Manager: Ready")
        print(f"   ✓ Pipeline: Ready")
        
        session_count = pipeline.session_manager.get_session_count()
        print(f"\n📈 Active Sessions: {session_count}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")


async def main():
    """Main application loop."""
    print_header()
    
    # Initialize pipeline
    print("⏳ Initializing system...")
    try:
        pipeline = RAGEnhancedPipeline(sf_mode="mock")
        print("✅ System ready!\n")
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        return
    
    # Get org ID
    org_id = input("Enter your org ID (or press Enter for 'demo_org'): ").strip()
    if not org_id:
        org_id = "demo_org"
    
    print(f"\n✓ Using org: {org_id}")
    
    session_id = None
    
    # Main loop
    while True:
        print_menu()
        choice = input("Choose an option (1-5): ").strip()
        
        if choice == '1':
            session_id = await analyze_requirement(pipeline, org_id)
        
        elif choice == '2':
            session_id = await ask_question(pipeline, org_id, session_id)
        
        elif choice == '3':
            view_history(pipeline, session_id)
        
        elif choice == '4':
            check_status(pipeline)
        
        elif choice == '5':
            print("\n👋 Goodbye!")
            pipeline.cleanup()
            break
        
        else:
            print("\n❌ Invalid choice. Please enter 1-5.")
        
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted. Goodbye!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
