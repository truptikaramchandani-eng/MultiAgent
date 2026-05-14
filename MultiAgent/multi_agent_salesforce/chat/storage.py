"""Chat history storage using SQLite.

This module provides persistent storage for chat sessions and messages
using SQLite database with ACID guarantees.

**Validates: Requirements 3.1-3.5, 12.3-12.4**
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from .models import ChatSession, Message


logger = logging.getLogger(__name__)


class ChatHistoryStore:
    """Persistent storage for chat history using SQLite.
    
    **Validates: Requirements 3.1-3.5, 12.3-12.4**
    """
    
    def __init__(self, db_path: str = "data/chat_history.db"):
        """Initialize SQLite connection and create schema.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Enable column access by name
        
        self._create_schema()
        logger.info(f"ChatHistoryStore initialized: {self.db_path}")
    
    def _create_schema(self) -> None:
        """Create database schema if not exists."""
        cursor = self.conn.cursor()
        
        # Sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                org_id TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                metadata TEXT
            )
        """)
        
        # Messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                metadata TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_org_id 
            ON sessions(org_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_updated_at 
            ON sessions(updated_at)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_session_id 
            ON messages(session_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_timestamp 
            ON messages(timestamp)
        """)
        
        self.conn.commit()
        logger.info("Database schema created successfully")
    
    def save_session(self, session: ChatSession) -> None:
        """Persist session metadata to database.
        
        Args:
            session: ChatSession to persist
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO sessions 
            (session_id, org_id, title, created_at, updated_at, metadata)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session.session_id,
            session.org_id,
            session.title,
            session.created_at.isoformat(),
            session.updated_at.isoformat(),
            json.dumps(session.metadata)
        ))
        
        self.conn.commit()
        logger.debug(f"Saved session: {session.session_id}")
    
    def save_message(self, session_id: str, message: Message) -> None:
        """Persist message to database (within 2 seconds).
        
        **Validates: Requirement 3.1** (persist within 2 seconds)
        
        Args:
            session_id: Parent session ID
            message: Message to persist
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO messages 
            (message_id, session_id, role, content, timestamp, metadata)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            message.message_id,
            session_id,
            message.role,
            message.content,
            message.timestamp.isoformat(),
            json.dumps(message.metadata)
        ))
        
        self.conn.commit()
        logger.debug(f"Saved message: {message.message_id}")
    
    def load_sessions(self, org_id: str) -> List[ChatSession]:
        """Load all sessions for organization.
        
        Args:
            org_id: Organization identifier
            
        Returns:
            List of ChatSession objects (without messages)
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT session_id, org_id, title, created_at, updated_at, metadata
            FROM sessions
            WHERE org_id = ?
            ORDER BY updated_at DESC
        """, (org_id,))
        
        sessions = []
        for row in cursor.fetchall():
            session = ChatSession(
                session_id=row["session_id"],
                org_id=row["org_id"],
                title=row["title"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
                messages=[],  # Messages loaded separately
                metadata=json.loads(row["metadata"]) if row["metadata"] else {}
            )
            sessions.append(session)
        
        logger.debug(f"Loaded {len(sessions)} sessions for org: {org_id}")
        return sessions
    
    def load_messages(self, session_id: str) -> List[Message]:
        """Load all messages for session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            List of Message objects ordered by timestamp
        """
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT message_id, session_id, role, content, timestamp, metadata
            FROM messages
            WHERE session_id = ?
            ORDER BY timestamp ASC
        """, (session_id,))
        
        messages = []
        for row in cursor.fetchall():
            message = Message(
                message_id=row["message_id"],
                session_id=row["session_id"],
                role=row["role"],
                content=row["content"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                metadata=json.loads(row["metadata"]) if row["metadata"] else {}
            )
            messages.append(message)
        
        logger.debug(f"Loaded {len(messages)} messages for session: {session_id}")
        return messages
    
    def load_session_with_messages(self, session_id: str) -> Optional[ChatSession]:
        """Load session with all messages.
        
        Args:
            session_id: Session identifier
            
        Returns:
            ChatSession with messages, or None if not found
        """
        cursor = self.conn.cursor()
        
        # Load session
        cursor.execute("""
            SELECT session_id, org_id, title, created_at, updated_at, metadata
            FROM sessions
            WHERE session_id = ?
        """, (session_id,))
        
        row = cursor.fetchone()
        if not row:
            logger.warning(f"Session not found: {session_id}")
            return None
        
        session = ChatSession(
            session_id=row["session_id"],
            org_id=row["org_id"],
            title=row["title"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            messages=[],
            metadata=json.loads(row["metadata"]) if row["metadata"] else {}
        )
        
        # Load messages
        session.messages = self.load_messages(session_id)
        
        return session
    
    def delete_session(self, session_id: str) -> None:
        """Delete session and all associated messages.
        
        Args:
            session_id: Session identifier
        """
        cursor = self.conn.cursor()
        
        # Delete messages (cascade should handle this, but explicit is better)
        cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        
        # Delete session
        cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        
        self.conn.commit()
        logger.info(f"Deleted session: {session_id}")
    
    def cleanup_old_sessions(self, days: int = 30) -> int:
        """Delete sessions older than specified days.
        
        **Validates: Requirement 3.4** (30-day retention)
        
        Args:
            days: Number of days to retain (default 30)
            
        Returns:
            Number of sessions deleted
        """
        cursor = self.conn.cursor()
        
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Find old sessions
        cursor.execute("""
            SELECT session_id FROM sessions
            WHERE updated_at < ?
        """, (cutoff_date.isoformat(),))
        
        old_sessions = [row["session_id"] for row in cursor.fetchall()]
        
        # Delete old sessions
        for session_id in old_sessions:
            self.delete_session(session_id)
        
        logger.info(f"Cleaned up {len(old_sessions)} old sessions (older than {days} days)")
        return len(old_sessions)
    
    def get_session_count(self, org_id: Optional[str] = None) -> int:
        """Get total number of sessions.
        
        Args:
            org_id: Optional organization filter
            
        Returns:
            Session count
        """
        cursor = self.conn.cursor()
        
        if org_id:
            cursor.execute("SELECT COUNT(*) as count FROM sessions WHERE org_id = ?", (org_id,))
        else:
            cursor.execute("SELECT COUNT(*) as count FROM sessions")
        
        return cursor.fetchone()["count"]
    
    def get_message_count(self, session_id: Optional[str] = None) -> int:
        """Get total number of messages.
        
        Args:
            session_id: Optional session filter
            
        Returns:
            Message count
        """
        cursor = self.conn.cursor()
        
        if session_id:
            cursor.execute("SELECT COUNT(*) as count FROM messages WHERE session_id = ?", (session_id,))
        else:
            cursor.execute("SELECT COUNT(*) as count FROM messages")
        
        return cursor.fetchone()["count"]
    
    def close(self) -> None:
        """Close database connection."""
        self.conn.close()
        logger.info("Database connection closed")
    
    def __del__(self):
        """Cleanup on deletion."""
        try:
            self.conn.close()
        except:
            pass
    
    def __repr__(self) -> str:
        """String representation."""
        return f"ChatHistoryStore(db_path={self.db_path})"
