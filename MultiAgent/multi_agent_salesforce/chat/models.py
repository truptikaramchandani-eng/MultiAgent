"""Core data models for Unified Intelligent Chat.

This module defines the data structures used throughout the chat system:
- Message: Individual chat messages
- ChatSession: Chat conversation sessions
- IntentResult: Query intent classification results
- HandlerResponse: Handler response format

**Validates: Requirements 3.2, 9.1-9.4, 13.1-13.5, 15.1-15.5**
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, List, Optional


@dataclass
class Message:
    """Represents a single chat message.
    
    **Validates: Requirements 3.2, 11.1-11.5**
    
    Attributes:
        message_id: Unique message identifier (UUID v4)
        session_id: Parent session identifier
        role: Message role ("user" or "assistant")
        content: Message text content
        timestamp: Message creation timestamp
        metadata: Additional message metadata (intent, sources, confidence, etc.)
    """
    message_id: str
    session_id: str
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate message fields."""
        if self.role not in ("user", "assistant"):
            raise ValueError(f"Invalid role: {self.role}. Must be 'user' or 'assistant'")
        
        if not self.content:
            raise ValueError("Message content cannot be empty")
        
        if not self.message_id:
            raise ValueError("Message ID cannot be empty")
        
        if not self.session_id:
            raise ValueError("Session ID cannot be empty")
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize message to dictionary for storage.
        
        Returns:
            Dictionary representation of message
        """
        return {
            "message_id": self.message_id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Message:
        """Deserialize message from dictionary.
        
        Args:
            data: Dictionary with message data
            
        Returns:
            Message instance
        """
        return cls(
            message_id=data["message_id"],
            session_id=data["session_id"],
            role=data["role"],
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            metadata=data.get("metadata", {})
        )
    
    def __repr__(self) -> str:
        """String representation of message."""
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"Message(role={self.role}, content='{content_preview}')"


@dataclass
class ChatSession:
    """Represents an independent chat conversation.
    
    **Validates: Requirements 2.1-2.5, 3.1-3.5**
    
    Attributes:
        session_id: Unique session identifier (UUID v4)
        org_id: Organization identifier
        title: Display title (max 50 chars)
        created_at: Session creation timestamp
        updated_at: Last update timestamp
        messages: Message history
        metadata: Additional session data
    """
    session_id: str
    org_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[Message] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate session fields."""
        if not self.session_id:
            raise ValueError("Session ID cannot be empty")
        
        if not self.org_id:
            raise ValueError("Organization ID cannot be empty")
        
        if len(self.title) > 50:
            raise ValueError(f"Title too long: {len(self.title)} chars (max 50)")
    
    def add_message(self, message: Message) -> None:
        """Add message and update timestamp.
        
        Args:
            message: Message to add
        """
        if message.session_id != self.session_id:
            raise ValueError(
                f"Message session_id {message.session_id} does not match "
                f"session {self.session_id}"
            )
        
        self.messages.append(message)
        self.updated_at = datetime.now()
    
    def get_context(self, max_messages: int = 20) -> List[Message]:
        """Get recent messages for context window.
        
        Args:
            max_messages: Maximum number of messages to return
            
        Returns:
            List of most recent messages (up to max_messages)
        """
        if len(self.messages) <= max_messages:
            return self.messages.copy()
        
        # Return the most recent max_messages
        return self.messages[-max_messages:]
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize session to dictionary.
        
        Returns:
            Dictionary representation of session
        """
        return {
            "session_id": self.session_id,
            "org_id": self.org_id,
            "title": self.title,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "messages": [msg.to_dict() for msg in self.messages],
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ChatSession:
        """Deserialize session from dictionary.
        
        Args:
            data: Dictionary with session data
            
        Returns:
            ChatSession instance
        """
        messages = [Message.from_dict(msg) for msg in data.get("messages", [])]
        
        return cls(
            session_id=data["session_id"],
            org_id=data["org_id"],
            title=data["title"],
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            messages=messages,
            metadata=data.get("metadata", {})
        )
    
    def __repr__(self) -> str:
        """String representation of session."""
        return (
            f"ChatSession(id={self.session_id[:8]}..., "
            f"title='{self.title}', messages={len(self.messages)})"
        )


@dataclass
class IntentResult:
    """Result of intent classification.
    
    **Validates: Requirements 9.1-9.4**
    
    Attributes:
        intent: Intent category (salesforce_org, requirement_analysis, knowledge_base, general_qa)
        confidence: Confidence score (0.0 to 1.0)
        keywords_matched: List of matched keywords
        processing_time_ms: Classification latency in milliseconds
    """
    intent: str
    confidence: float
    keywords_matched: List[str]
    processing_time_ms: float
    
    def __post_init__(self):
        """Validate intent result fields."""
        valid_intents = ["salesforce_metadata", "salesforce_org", "requirement_analysis", "knowledge_base", "general_qa"]
        if self.intent not in valid_intents:
            raise ValueError(
                f"Invalid intent: {self.intent}. Must be one of {valid_intents}"
            )
        
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(
                f"Invalid confidence: {self.confidence}. Must be between 0.0 and 1.0"
            )
        
        if self.processing_time_ms < 0:
            raise ValueError(
                f"Invalid processing time: {self.processing_time_ms}. Must be >= 0"
            )
    
    def should_log_for_review(self, threshold: float = 0.7) -> bool:
        """Check if confidence is below threshold for manual review.
        
        Args:
            threshold: Confidence threshold (default 0.7)
            
        Returns:
            True if confidence is below threshold
        """
        return self.confidence < threshold
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary.
        
        Returns:
            Dictionary representation
        """
        return {
            "intent": self.intent,
            "confidence": self.confidence,
            "keywords_matched": self.keywords_matched,
            "processing_time_ms": self.processing_time_ms
        }
    
    def __repr__(self) -> str:
        """String representation of intent result."""
        return (
            f"IntentResult(intent={self.intent}, "
            f"confidence={self.confidence:.2f}, "
            f"keywords={len(self.keywords_matched)})"
        )


@dataclass
class HandlerResponse:
    """Response from intent handler.
    
    **Validates: Requirements 13.1-13.5, 15.1-15.5**
    
    Attributes:
        content: Response text
        source: Source attribution
        metadata: Handler-specific data (sources, confidence, etc.)
        error: Error message if failed (None if successful)
    """
    content: str
    source: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    
    def __post_init__(self):
        """Validate handler response fields."""
        if not self.content and not self.error:
            raise ValueError("Response must have either content or error")
        
        if not self.source:
            raise ValueError("Source attribution cannot be empty")
    
    def format_for_display(self) -> str:
        """Format response with source attribution.
        
        Returns:
            Formatted response string with source
        """
        if self.error:
            return f"❌ Error: {self.error}\n\nSource: {self.source}"
        
        formatted = self.content
        
        # Add source attribution
        formatted += f"\n\n---\n**Source:** {self.source}"
        
        # Add additional metadata if available
        if "confidence" in self.metadata:
            formatted += f" | Confidence: {self.metadata['confidence']}"
        
        if "num_sources" in self.metadata:
            formatted += f" | Sources: {self.metadata['num_sources']}"
        
        return formatted
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary.
        
        Returns:
            Dictionary representation
        """
        return {
            "content": self.content,
            "source": self.source,
            "metadata": self.metadata,
            "error": self.error
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> HandlerResponse:
        """Deserialize from dictionary.
        
        Args:
            data: Dictionary with response data
            
        Returns:
            HandlerResponse instance
        """
        return cls(
            content=data["content"],
            source=data["source"],
            metadata=data.get("metadata", {}),
            error=data.get("error")
        )
    
    def __repr__(self) -> str:
        """String representation of handler response."""
        if self.error:
            return f"HandlerResponse(error='{self.error}')"
        
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"HandlerResponse(source={self.source}, content='{content_preview}')"


def create_message(
    session_id: str,
    role: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> Message:
    """Factory function to create a new message with auto-generated ID.
    
    Args:
        session_id: Parent session ID
        role: Message role ("user" or "assistant")
        content: Message content
        metadata: Optional metadata
        
    Returns:
        New Message instance
    """
    return Message(
        message_id=str(uuid.uuid4()),
        session_id=session_id,
        role=role,
        content=content,
        timestamp=datetime.now(),
        metadata=metadata or {}
    )


def create_session(
    org_id: str,
    title: str = "New Chat",
    metadata: Optional[Dict[str, Any]] = None
) -> ChatSession:
    """Factory function to create a new chat session with auto-generated ID.
    
    Args:
        org_id: Organization identifier
        title: Session title (default "New Chat")
        metadata: Optional metadata
        
    Returns:
        New ChatSession instance
    """
    now = datetime.now()
    return ChatSession(
        session_id=str(uuid.uuid4()),
        org_id=org_id,
        title=title,
        created_at=now,
        updated_at=now,
        messages=[],
        metadata=metadata or {}
    )
