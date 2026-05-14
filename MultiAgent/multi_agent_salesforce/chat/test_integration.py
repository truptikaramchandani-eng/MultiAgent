"""Integration tests for Unified Intelligent Chat.

This module tests the complete flow from user input to response.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
import tempfile

from chat.models import create_session, create_message
from chat.storage import ChatHistoryStore
from chat.session_manager import ChatSessionManager
from chat.router import QueryRouter
from chat.handlers import (
    SalesforceMetadataHandler,
    RequirementAnalysisHandler,
    KnowledgeBaseHandler,
    GeneralQAHandler
)


def test_data_model_serialization():
    """Test message and session serialization round-trip."""
    # Create session
    session = create_session(org_id="test_org", title="Test Chat")
    
    # Add message
    message = create_message(
        session_id=session.session_id,
        role="user",
        content="Test message"
    )
    session.add_message(message)
    
    # Serialize and deserialize
    session_dict = session.to_dict()
    restored_session = session.__class__.from_dict(session_dict)
    
    assert restored_session.session_id == session.session_id
    assert restored_session.org_id == session.org_id
    assert restored_session.title == session.title
    assert len(restored_session.messages) == 1
    assert restored_session.messages[0].content == "Test message"
    
    print("✅ Data model serialization test passed")


def test_storage_persistence():
    """Test session and message persistence."""
    # Create temporary database
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name
    
    try:
        # Create storage
        storage = ChatHistoryStore(db_path=db_path)
        
        # Create session
        session = create_session(org_id="test_org", title="Test Chat")
        storage.save_session(session)
        
        # Add message
        message = create_message(
            session_id=session.session_id,
            role="user",
            content="Test message"
        )
        storage.save_message(session.session_id, message)
        
        # Load session
        loaded_sessions = storage.load_sessions("test_org")
        assert len(loaded_sessions) == 1
        assert loaded_sessions[0].session_id == session.session_id
        
        # Load messages
        loaded_messages = storage.load_messages(session.session_id)
        assert len(loaded_messages) == 1
        assert loaded_messages[0].content == "Test message"
        
        # Load session with messages
        full_session = storage.load_session_with_messages(session.session_id)
        assert full_session is not None
        assert len(full_session.messages) == 1
        
        storage.close()
        print("✅ Storage persistence test passed")
        
    finally:
        # Cleanup
        Path(db_path).unlink(missing_ok=True)


def test_session_manager():
    """Test session manager operations."""
    # Create temporary database
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name
    
    try:
        storage = ChatHistoryStore(db_path=db_path)
        manager = ChatSessionManager(storage=storage)
        
        # Create session
        session = manager.create_session(org_id="test_org")
        assert session.session_id is not None
        
        # Add message
        message = manager.add_message(
            session_id=session.session_id,
            role="user",
            content="Hello, this is a test message for title generation"
        )
        assert message.message_id is not None
        
        # Generate title
        title = manager.generate_title(session.session_id)
        assert len(title) <= 53  # 50 chars + "..."
        assert "Hello" in title
        
        # Get context
        context = manager.get_context(session.session_id)
        assert len(context) == 1
        
        # Delete session
        deleted = manager.delete_session(session.session_id)
        assert deleted is True
        
        storage.close()
        print("✅ Session manager test passed")
        
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_intent_classification():
    """Test query intent classification."""
    handlers = {
        "salesforce_org": SalesforceMetadataHandler(),
        "requirement_analysis": RequirementAnalysisHandler(),
        "knowledge_base": KnowledgeBaseHandler(),
        "general_qa": GeneralQAHandler()
    }
    
    router = QueryRouter(handlers=handlers)
    
    # Test Salesforce org intent
    result = router.classify_intent("list all custom objects in my org")
    assert result.intent == "salesforce_org"
    assert result.confidence > 0.0
    assert result.processing_time_ms < 100  # Should be fast
    print(f"  Salesforce org: {result.intent} (confidence={result.confidence:.2f})")
    
    # Test knowledge base intent (use clear knowledge base query)
    result = router.classify_intent("explain what is a validation rule in Salesforce")
    assert result.intent == "knowledge_base"
    print(f"  Knowledge base: {result.intent} (confidence={result.confidence:.2f})")
    
    # Test requirement analysis intent
    result = router.classify_intent("build a Lightning Web Component for account management")
    assert result.intent == "requirement_analysis"
    print(f"  Requirement analysis: {result.intent} (confidence={result.confidence:.2f})")
    
    # Test general Q&A fallback
    result = router.classify_intent("hello how are you today?")
    assert result.intent == "general_qa"
    print(f"  General Q&A: {result.intent} (confidence={result.confidence:.2f})")
    
    print("✅ Intent classification test passed")


def test_context_window():
    """Test context window management."""
    session = create_session(org_id="test_org")
    
    # Add 25 messages
    for i in range(25):
        message = create_message(
            session_id=session.session_id,
            role="user" if i % 2 == 0 else "assistant",
            content=f"Message {i}"
        )
        session.add_message(message)
    
    # Get context (should return only 20 most recent)
    context = session.get_context(max_messages=20)
    assert len(context) == 20
    assert context[0].content == "Message 5"  # Oldest in window
    assert context[-1].content == "Message 24"  # Most recent
    
    print("✅ Context window test passed")


def test_session_cleanup():
    """Test old session cleanup."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name
    
    try:
        storage = ChatHistoryStore(db_path=db_path)
        
        # Create session
        session = create_session(org_id="test_org")
        storage.save_session(session)
        
        # Cleanup (should not delete recent session)
        cleaned = storage.cleanup_old_sessions(days=30)
        assert cleaned == 0
        
        # Verify session still exists
        sessions = storage.load_sessions("test_org")
        assert len(sessions) == 1
        
        storage.close()
        print("✅ Session cleanup test passed")
        
    finally:
        Path(db_path).unlink(missing_ok=True)


if __name__ == "__main__":
    print("Running Unified Intelligent Chat integration tests...\n")
    
    test_data_model_serialization()
    test_storage_persistence()
    test_session_manager()
    test_intent_classification()
    test_context_window()
    test_session_cleanup()
    
    print("\n✅ All integration tests passed!")
