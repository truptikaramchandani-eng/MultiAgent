"""Session Manager for unified chat with persistence.

This module manages multiple parallel chat sessions with automatic
persistence to disk via ChatHistoryStore.

**Validates: Requirements 2.1-2.5, 4.1-4.4, 14.1-14.4**
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from .models import ChatSession, Message, create_session, create_message
from .storage import ChatHistoryStore


logger = logging.getLogger(__name__)


class ChatSessionManager:
    """Manage multiple parallel chat sessions with persistence.
    
    **Validates: Requirements 2.1-2.5, 4.1-4.4, 14.1-14.4**
    """
    
    def __init__(self, storage: ChatHistoryStore):
        """Initialize session manager.
        
        Args:
            storage: ChatHistoryStore for persistence
        """
        self.storage = storage
        self.sessions: Dict[str, ChatSession] = {}
        
        logger.info("ChatSessionManager initialized")
    
    def create_session(
        self,
        org_id: str,
        title: str = "New Chat"
    ) -> ChatSession:
        """Create new chat session with unique UUID.
        
        **Validates: Requirements 2.1, 4.1, 4.2** (UUID generation, default title)
        
        Args:
            org_id: Organization identifier
            title: Session title (default "New Chat")
            
        Returns:
            Created ChatSession
        """
        session = create_session(org_id=org_id, title=title)
        
        # Store in memory
        self.sessions[session.session_id] = session
        
        # Persist to disk
        self.storage.save_session(session)
        
        logger.info(f"Created session: {session.session_id} for org: {org_id}")
        return session
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """Retrieve session by ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            ChatSession if found, None otherwise
        """
        # Check memory first
        if session_id in self.sessions:
            return self.sessions[session_id]
        
        # Load from disk if not in memory
        session = self.storage.load_session_with_messages(session_id)
        if session:
            self.sessions[session_id] = session
            logger.debug(f"Loaded session from disk: {session_id}")
        
        return session
    
    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None
    ) -> Message:
        """Add message to session history.
        
        **Validates: Requirements 2.2, 3.1** (independent history, persistence)
        
        Args:
            session_id: Session identifier
            role: Message role ("user" or "assistant")
            content: Message content
            metadata: Optional message metadata
            
        Returns:
            Created Message
            
        Raises:
            ValueError: If session not found
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        
        # Create message
        message = create_message(
            session_id=session_id,
            role=role,
            content=content,
            metadata=metadata
        )
        
        # Add to session
        session.add_message(message)
        
        # Persist message to disk (within 2 seconds per requirement)
        self.storage.save_message(session_id, message)
        
        # Update session timestamp
        self.storage.save_session(session)
        
        logger.debug(f"Added {role} message to session: {session_id}")
        return message
    
    def generate_title(self, session_id: str) -> str:
        """Generate descriptive title from first message (50 char limit).
        
        **Validates: Requirements 4.2, 4.3, 4.4** (title generation, truncation)
        
        Args:
            session_id: Session identifier
            
        Returns:
            Generated title
            
        Raises:
            ValueError: If session not found or has no messages
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        
        if not session.messages:
            return "New Chat"
        
        # Get first user message
        first_message = None
        for msg in session.messages:
            if msg.role == "user":
                first_message = msg
                break
        
        if not first_message:
            return "New Chat"
        
        # Generate title from first 50 characters
        title = first_message.content[:50]
        if len(first_message.content) > 50:
            title += "..."
        
        # Update session title
        session.title = title
        self.storage.save_session(session)
        
        logger.debug(f"Generated title for session {session_id}: '{title}'")
        return title
    
    def delete_session(self, session_id: str) -> bool:
        """Delete session from memory and storage.
        
        **Validates: Requirement 12.3, 12.4** (deletion)
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if deleted, False if not found
        """
        # Remove from memory
        if session_id in self.sessions:
            del self.sessions[session_id]
        
        # Delete from storage
        try:
            self.storage.delete_session(session_id)
            logger.info(f"Deleted session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete session {session_id}: {e}")
            return False
    
    def get_context(self, session_id: str, max_messages: int = 20) -> List[Message]:
        """Get recent messages for context window.
        
        **Validates: Requirement 14.3** (context window management)
        
        Args:
            session_id: Session identifier
            max_messages: Maximum number of messages (default 20)
            
        Returns:
            List of most recent messages
            
        Raises:
            ValueError: If session not found
        """
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")
        
        return session.get_context(max_messages=max_messages)
    
    def load_all_sessions(self, org_id: str) -> List[ChatSession]:
        """Load all sessions for organization.
        
        Args:
            org_id: Organization identifier
            
        Returns:
            List of ChatSession objects
        """
        sessions = self.storage.load_sessions(org_id)
        
        # Add to memory cache
        for session in sessions:
            self.sessions[session.session_id] = session
        
        logger.info(f"Loaded {len(sessions)} sessions for org: {org_id}")
        return sessions
    
    def get_session_list(self, org_id: str) -> List[Dict]:
        """Get list of sessions with metadata for display.
        
        Args:
            org_id: Organization identifier
            
        Returns:
            List of session metadata dictionaries
        """
        sessions = self.load_all_sessions(org_id)
        
        return [
            {
                "session_id": s.session_id,
                "title": s.title,
                "created_at": s.created_at,
                "updated_at": s.updated_at,
                "message_count": len(s.messages)
            }
            for s in sessions
        ]
    
    def __repr__(self) -> str:
        """String representation."""
        return f"ChatSessionManager(sessions={len(self.sessions)})"
