"""Memory Manager for conversation history and context.

This module provides memory management with async I/O, conversation history tracking,
and semantic search capabilities.

**Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5**
"""

import logging
import asyncio
import aiofiles
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict, Optional, Any
from pathlib import Path
from enum import Enum


logger = logging.getLogger(__name__)


class MessageRole(Enum):
    """Message role enumeration."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


@dataclass
class Message:
    """Conversation message data class.
    
    Attributes:
        role: Message role (user, assistant, system)
        content: Message content
        timestamp: Message timestamp
        metadata: Additional message metadata
    """
    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary.
        
        Returns:
            Dictionary representation of message
        """
        return {
            "role": self.role.value,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Message':
        """Create message from dictionary.
        
        Args:
            data: Dictionary with message data
            
        Returns:
            Message object
        """
        return cls(
            role=MessageRole(data["role"]),
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            metadata=data.get("metadata", {})
        )


@dataclass
class ConversationHistory:
    """Conversation history for a session.
    
    Attributes:
        session_id: Session identifier
        messages: List of messages in chronological order
        max_messages: Maximum number of messages to retain
        created_at: History creation timestamp
        last_updated: Last update timestamp
    """
    session_id: str
    messages: List[Message] = field(default_factory=list)
    max_messages: int = 100
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    
    def add_message(self, message: Message) -> None:
        """Add a message to history.
        
        **Validates: Requirement 5.2** (conversation history)
        
        Args:
            message: Message to add
        """
        self.messages.append(message)
        self.last_updated = datetime.now()
        
        # Trim if exceeds max
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
            logger.debug(
                f"Trimmed history for session {self.session_id} "
                f"to {self.max_messages} messages"
            )
    
    def get_recent_messages(self, n: int = 10) -> List[Message]:
        """Get the n most recent messages.
        
        Args:
            n: Number of recent messages to retrieve
            
        Returns:
            List of recent messages
        """
        return self.messages[-n:] if self.messages else []
    
    def get_messages_by_role(self, role: MessageRole) -> List[Message]:
        """Get all messages by role.
        
        Args:
            role: Message role to filter by
            
        Returns:
            List of messages with specified role
        """
        return [msg for msg in self.messages if msg.role == role]
    
    def search_messages(self, query: str, case_sensitive: bool = False) -> List[Message]:
        """Search messages by content.
        
        **Validates: Requirement 5.3** (search conversation history)
        
        Args:
            query: Search query string
            case_sensitive: Whether search is case-sensitive
            
        Returns:
            List of messages matching query
        """
        if not case_sensitive:
            query = query.lower()
        
        results = []
        for msg in self.messages:
            content = msg.content if case_sensitive else msg.content.lower()
            if query in content:
                results.append(msg)
        
        return results
    
    def clear(self) -> None:
        """Clear all messages from history."""
        self.messages = []
        self.last_updated = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert history to dictionary.
        
        Returns:
            Dictionary representation of history
        """
        return {
            "session_id": self.session_id,
            "messages": [msg.to_dict() for msg in self.messages],
            "max_messages": self.max_messages,
            "created_at": self.created_at.isoformat(),
            "last_updated": self.last_updated.isoformat(),
            "message_count": len(self.messages)
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversationHistory':
        """Create history from dictionary.
        
        Args:
            data: Dictionary with history data
            
        Returns:
            ConversationHistory object
        """
        history = cls(
            session_id=data["session_id"],
            max_messages=data.get("max_messages", 100),
            created_at=datetime.fromisoformat(data["created_at"]),
            last_updated=datetime.fromisoformat(data["last_updated"])
        )
        
        history.messages = [
            Message.from_dict(msg_data)
            for msg_data in data.get("messages", [])
        ]
        
        return history


@dataclass
class MemoryManagerConfig:
    """Configuration for Memory Manager.
    
    Attributes:
        storage_dir: Directory for persistent storage
        max_messages_per_session: Maximum messages per session
        enable_persistence: Whether to enable persistent storage
        auto_save_interval: Interval for auto-save (seconds, 0 = disabled)
    """
    storage_dir: str = "session_memory"
    max_messages_per_session: int = 100
    enable_persistence: bool = True
    auto_save_interval: int = 60  # 1 minute


class MemoryManager:
    """Memory Manager for conversation history and context.
    
    This manager implements:
    - Async I/O for non-blocking operations
    - Conversation history tracking per session
    - Message search capabilities
    - Persistent storage to disk
    - Automatic saving
    
    **Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5**
    """
    
    def __init__(self, config: Optional[MemoryManagerConfig] = None):
        """Initialize the Memory Manager.
        
        **Validates: Requirement 5.1** (memory management)
        
        Args:
            config: Memory Manager configuration (uses defaults if not provided)
        """
        self.config = config or MemoryManagerConfig()
        self.histories: Dict[str, ConversationHistory] = {}
        self._save_task: Optional[asyncio.Task] = None
        
        # Create storage directory
        if self.config.enable_persistence:
            self.storage_path = Path(self.config.storage_dir)
            self.storage_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Memory storage directory: {self.storage_path}")
        
        logger.info(
            f"Memory Manager initialized: "
            f"max_messages={self.config.max_messages_per_session}, "
            f"persistence={self.config.enable_persistence}"
        )
        
        # Start auto-save task if enabled (only if event loop is running)
        if self.config.enable_persistence and self.config.auto_save_interval > 0:
            try:
                self._start_auto_save_task()
            except RuntimeError:
                # No event loop running yet - auto-save task will be started manually if needed
                logger.debug("No event loop running - auto-save task not started")
    
    def get_or_create_history(self, session_id: str) -> ConversationHistory:
        """Get or create conversation history for a session.
        
        **Validates: Requirement 5.2** (conversation history)
        
        Args:
            session_id: Session identifier
            
        Returns:
            ConversationHistory object
        """
        if session_id not in self.histories:
            self.histories[session_id] = ConversationHistory(
                session_id=session_id,
                max_messages=self.config.max_messages_per_session
            )
            logger.info(f"Created new conversation history for session: {session_id}")
        
        return self.histories[session_id]
    
    async def add_message(
        self,
        session_id: str,
        role: MessageRole,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Message:
        """Add a message to session history.
        
        **Validates: Requirements 5.1, 5.2** (async I/O, history tracking)
        
        Args:
            session_id: Session identifier
            role: Message role
            content: Message content
            metadata: Optional message metadata
            
        Returns:
            Created Message object
        """
        history = self.get_or_create_history(session_id)
        
        message = Message(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        
        history.add_message(message)
        
        logger.debug(
            f"Added {role.value} message to session {session_id}: "
            f"{content[:50]}..."
        )
        
        return message
    
    async def get_history(self, session_id: str) -> Optional[ConversationHistory]:
        """Get conversation history for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            ConversationHistory object if found, None otherwise
        """
        return self.histories.get(session_id)
    
    async def get_recent_messages(
        self,
        session_id: str,
        n: int = 10
    ) -> List[Message]:
        """Get recent messages for a session.
        
        **Validates: Requirement 5.2** (retrieve conversation history)
        
        Args:
            session_id: Session identifier
            n: Number of recent messages to retrieve
            
        Returns:
            List of recent messages
        """
        history = self.histories.get(session_id)
        if not history:
            return []
        
        return history.get_recent_messages(n)
    
    async def search_history(
        self,
        session_id: str,
        query: str,
        case_sensitive: bool = False
    ) -> List[Message]:
        """Search conversation history for a session.
        
        **Validates: Requirement 5.3** (search conversation history)
        
        Args:
            session_id: Session identifier
            query: Search query string
            case_sensitive: Whether search is case-sensitive
            
        Returns:
            List of messages matching query
        """
        history = self.histories.get(session_id)
        if not history:
            return []
        
        results = history.search_messages(query, case_sensitive)
        
        logger.debug(
            f"Search in session {session_id} for '{query}': "
            f"{len(results)} results"
        )
        
        return results
    
    async def clear_history(self, session_id: str) -> bool:
        """Clear conversation history for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if cleared, False if session not found
        """
        history = self.histories.get(session_id)
        if not history:
            return False
        
        history.clear()
        logger.info(f"Cleared history for session: {session_id}")
        return True
    
    async def delete_history(self, session_id: str) -> bool:
        """Delete conversation history for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if deleted, False if session not found
        """
        if session_id in self.histories:
            del self.histories[session_id]
            
            # Delete persisted file if exists
            if self.config.enable_persistence:
                file_path = self._get_history_file_path(session_id)
                if file_path.exists():
                    file_path.unlink()
            
            logger.info(f"Deleted history for session: {session_id}")
            return True
        
        return False
    
    async def save_history(self, session_id: str) -> bool:
        """Save conversation history to disk.
        
        **Validates: Requirements 5.4, 5.5** (async I/O, persistence)
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if saved, False if session not found or persistence disabled
        """
        if not self.config.enable_persistence:
            return False
        
        history = self.histories.get(session_id)
        if not history:
            return False
        
        file_path = self._get_history_file_path(session_id)
        
        try:
            # Async file write
            async with aiofiles.open(file_path, 'w') as f:
                await f.write(json.dumps(history.to_dict(), indent=2))
            
            logger.debug(f"Saved history for session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save history for session {session_id}: {e}")
            return False
    
    async def load_history(self, session_id: str) -> Optional[ConversationHistory]:
        """Load conversation history from disk.
        
        **Validates: Requirements 5.4, 5.5** (async I/O, persistence)
        
        Args:
            session_id: Session identifier
            
        Returns:
            ConversationHistory object if loaded, None otherwise
        """
        if not self.config.enable_persistence:
            return None
        
        file_path = self._get_history_file_path(session_id)
        
        if not file_path.exists():
            return None
        
        try:
            # Async file read
            async with aiofiles.open(file_path, 'r') as f:
                content = await f.read()
                data = json.loads(content)
            
            history = ConversationHistory.from_dict(data)
            self.histories[session_id] = history
            
            logger.info(
                f"Loaded history for session {session_id}: "
                f"{len(history.messages)} messages"
            )
            
            return history
            
        except Exception as e:
            logger.error(f"Failed to load history for session {session_id}: {e}")
            return None
    
    async def save_all_histories(self) -> int:
        """Save all conversation histories to disk.
        
        Returns:
            Number of histories saved
        """
        if not self.config.enable_persistence:
            return 0
        
        saved_count = 0
        for session_id in self.histories.keys():
            if await self.save_history(session_id):
                saved_count += 1
        
        logger.info(f"Saved {saved_count} conversation histories")
        return saved_count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics.
        
        Returns:
            Dictionary with memory statistics
        """
        total_messages = sum(
            len(history.messages)
            for history in self.histories.values()
        )
        
        return {
            "total_sessions": len(self.histories),
            "total_messages": total_messages,
            "avg_messages_per_session": (
                total_messages / len(self.histories)
                if self.histories else 0
            ),
            "config": {
                "max_messages_per_session": self.config.max_messages_per_session,
                "persistence_enabled": self.config.enable_persistence,
                "storage_dir": self.config.storage_dir,
                "auto_save_interval": self.config.auto_save_interval
            }
        }
    
    def _get_history_file_path(self, session_id: str) -> Path:
        """Get file path for session history.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Path to history file
        """
        return self.storage_path / f"{session_id}.json"
    
    def _start_auto_save_task(self) -> None:
        """Start the automatic save background task."""
        async def auto_save_loop():
            """Background task for periodic saving."""
            while True:
                try:
                    await asyncio.sleep(self.config.auto_save_interval)
                    await self.save_all_histories()
                except asyncio.CancelledError:
                    logger.info("Auto-save task cancelled")
                    break
                except Exception as e:
                    logger.error(f"Error in auto-save task: {e}", exc_info=True)
        
        self._save_task = asyncio.create_task(auto_save_loop())
        logger.info("Started automatic save task")
    
    def stop_auto_save_task(self) -> None:
        """Stop the automatic save background task."""
        if self._save_task:
            self._save_task.cancel()
            logger.info("Stopped automatic save task")
    
    def __repr__(self) -> str:
        """String representation of Memory Manager."""
        return (
            f"MemoryManager(sessions={len(self.histories)}, "
            f"persistence={self.config.enable_persistence})"
        )
    
    def __del__(self):
        """Cleanup on deletion."""
        self.stop_auto_save_task()
