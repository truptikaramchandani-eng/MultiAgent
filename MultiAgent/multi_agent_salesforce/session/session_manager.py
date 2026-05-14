"""Session Manager for multi-session support.

This module provides session management with UUID generation, timeout handling,
and automatic cleanup for expired sessions.

**Validates: Requirements 4.1, 4.2, 4.3, 4.4**
"""

import logging
import uuid
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Optional, Any, List
from enum import Enum


logger = logging.getLogger(__name__)


class SessionStatus(Enum):
    """Session status enumeration."""
    ACTIVE = "active"
    IDLE = "idle"
    EXPIRED = "expired"
    TERMINATED = "terminated"


@dataclass
class Session:
    """Session data class.
    
    Attributes:
        session_id: Unique session identifier (UUID)
        org_id: Organization identifier
        created_at: Session creation timestamp
        last_activity: Last activity timestamp
        status: Current session status
        metadata: Additional session metadata
        timeout_seconds: Session timeout in seconds
    """
    session_id: str
    org_id: str
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    status: SessionStatus = SessionStatus.ACTIVE
    metadata: Dict[str, Any] = field(default_factory=dict)
    timeout_seconds: int = 1800  # 30 minutes default
    
    def is_expired(self) -> bool:
        """Check if session has expired.
        
        Returns:
            True if session has exceeded timeout, False otherwise
        """
        if self.status == SessionStatus.TERMINATED:
            return True
        
        timeout_delta = timedelta(seconds=self.timeout_seconds)
        return datetime.now() - self.last_activity > timeout_delta
    
    def update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.now()
        if self.status == SessionStatus.IDLE:
            self.status = SessionStatus.ACTIVE
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary.
        
        Returns:
            Dictionary representation of session
        """
        return {
            "session_id": self.session_id,
            "org_id": self.org_id,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "status": self.status.value,
            "metadata": self.metadata,
            "timeout_seconds": self.timeout_seconds,
            "is_expired": self.is_expired()
        }


@dataclass
class SessionManagerConfig:
    """Configuration for Session Manager.
    
    Attributes:
        default_timeout_seconds: Default session timeout (default: 1800 = 30 min)
        cleanup_interval_seconds: Interval for cleanup task (default: 300 = 5 min)
        max_sessions_per_org: Maximum sessions per org (default: 10)
        enable_auto_cleanup: Whether to enable automatic cleanup (default: True)
    """
    default_timeout_seconds: int = 1800  # 30 minutes
    cleanup_interval_seconds: int = 300  # 5 minutes
    max_sessions_per_org: int = 10
    enable_auto_cleanup: bool = True


class SessionManager:
    """Session Manager for multi-session support.
    
    This manager implements:
    - UUID-based session identification
    - Session timeout tracking
    - Automatic cleanup of expired sessions
    - Org-specific session management
    - Session lifecycle management
    
    **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
    """
    
    def __init__(self, config: Optional[SessionManagerConfig] = None):
        """Initialize the Session Manager.
        
        **Validates: Requirement 4.1** (session management)
        
        Args:
            config: Session Manager configuration (uses defaults if not provided)
        """
        self.config = config or SessionManagerConfig()
        self.sessions: Dict[str, Session] = {}
        self._cleanup_task: Optional[asyncio.Task] = None
        
        logger.info(
            f"Session Manager initialized: "
            f"timeout={self.config.default_timeout_seconds}s, "
            f"cleanup_interval={self.config.cleanup_interval_seconds}s"
        )
        
        # Start cleanup task if enabled (only if event loop is running)
        if self.config.enable_auto_cleanup:
            try:
                self._start_cleanup_task()
            except RuntimeError:
                # No event loop running yet - cleanup task will be started manually if needed
                logger.debug("No event loop running - cleanup task not started")
    
    def create_session(
        self,
        org_id: str,
        timeout_seconds: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Session:
        """Create a new session.
        
        **Validates: Requirements 4.1, 4.2** (UUID generation, timeout)
        
        Args:
            org_id: Organization identifier
            timeout_seconds: Session timeout (uses default if not provided)
            metadata: Optional session metadata
            
        Returns:
            Created Session object
            
        Raises:
            ValueError: If max sessions per org exceeded
        """
        # Check max sessions per org
        org_sessions = self.get_sessions_by_org(org_id)
        if len(org_sessions) >= self.config.max_sessions_per_org:
            logger.warning(
                f"Max sessions ({self.config.max_sessions_per_org}) "
                f"reached for org: {org_id}"
            )
            raise ValueError(
                f"Maximum sessions ({self.config.max_sessions_per_org}) "
                f"reached for org: {org_id}"
            )
        
        # Generate UUID for session
        # **Validates: Requirement 4.1**
        session_id = str(uuid.uuid4())
        
        # Use default timeout if not specified
        if timeout_seconds is None:
            timeout_seconds = self.config.default_timeout_seconds
        
        # Create session
        session = Session(
            session_id=session_id,
            org_id=org_id,
            timeout_seconds=timeout_seconds,
            metadata=metadata or {}
        )
        
        # Store session
        self.sessions[session_id] = session
        
        logger.info(
            f"Created session: {session_id} for org: {org_id} "
            f"(timeout: {timeout_seconds}s)"
        )
        
        return session
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session object if found, None otherwise
        """
        session = self.sessions.get(session_id)
        
        if session:
            # Check if expired
            if session.is_expired():
                logger.warning(f"Session {session_id} has expired")
                session.status = SessionStatus.EXPIRED
                return None
            
            # Update activity
            session.update_activity()
        
        return session
    
    def get_sessions_by_org(self, org_id: str) -> List[Session]:
        """Get all sessions for an organization.
        
        Args:
            org_id: Organization identifier
            
        Returns:
            List of Session objects for the org
        """
        return [
            session for session in self.sessions.values()
            if session.org_id == org_id and not session.is_expired()
        ]
    
    def update_session_activity(self, session_id: str) -> bool:
        """Update session activity timestamp.
        
        **Validates: Requirement 4.2** (timeout tracking)
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if updated, False if session not found or expired
        """
        session = self.sessions.get(session_id)
        
        if not session:
            logger.warning(f"Session not found: {session_id}")
            return False
        
        if session.is_expired():
            logger.warning(f"Cannot update expired session: {session_id}")
            session.status = SessionStatus.EXPIRED
            return False
        
        session.update_activity()
        logger.debug(f"Updated activity for session: {session_id}")
        return True
    
    def terminate_session(self, session_id: str) -> bool:
        """Terminate a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if terminated, False if session not found
        """
        session = self.sessions.get(session_id)
        
        if not session:
            logger.warning(f"Session not found: {session_id}")
            return False
        
        session.status = SessionStatus.TERMINATED
        logger.info(f"Terminated session: {session_id}")
        return True
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if deleted, False if session not found
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Deleted session: {session_id}")
            return True
        
        logger.warning(f"Session not found: {session_id}")
        return False
    
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions.
        
        **Validates: Requirements 4.3, 4.4** (automatic cleanup)
        
        Returns:
            Number of sessions cleaned up
        """
        expired_sessions = [
            session_id for session_id, session in self.sessions.items()
            if session.is_expired()
        ]
        
        for session_id in expired_sessions:
            self.delete_session(session_id)
        
        if expired_sessions:
            logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
        
        return len(expired_sessions)
    
    def get_all_sessions(self) -> List[Session]:
        """Get all active sessions.
        
        Returns:
            List of all Session objects
        """
        return list(self.sessions.values())
    
    def get_session_count(self) -> int:
        """Get total number of sessions.
        
        Returns:
            Total session count
        """
        return len(self.sessions)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get session statistics.
        
        Returns:
            Dictionary with session statistics
        """
        total_sessions = len(self.sessions)
        active_sessions = sum(
            1 for s in self.sessions.values()
            if s.status == SessionStatus.ACTIVE and not s.is_expired()
        )
        expired_sessions = sum(
            1 for s in self.sessions.values()
            if s.is_expired()
        )
        
        # Count sessions per org
        org_counts = {}
        for session in self.sessions.values():
            org_counts[session.org_id] = org_counts.get(session.org_id, 0) + 1
        
        return {
            "total_sessions": total_sessions,
            "active_sessions": active_sessions,
            "expired_sessions": expired_sessions,
            "sessions_per_org": org_counts,
            "config": {
                "default_timeout_seconds": self.config.default_timeout_seconds,
                "cleanup_interval_seconds": self.config.cleanup_interval_seconds,
                "max_sessions_per_org": self.config.max_sessions_per_org,
                "auto_cleanup_enabled": self.config.enable_auto_cleanup
            }
        }
    
    def _start_cleanup_task(self) -> None:
        """Start the automatic cleanup background task.
        
        **Validates: Requirement 4.4** (automatic cleanup)
        """
        async def cleanup_loop():
            """Background task for periodic cleanup."""
            while True:
                try:
                    await asyncio.sleep(self.config.cleanup_interval_seconds)
                    self.cleanup_expired_sessions()
                except asyncio.CancelledError:
                    logger.info("Cleanup task cancelled")
                    break
                except Exception as e:
                    logger.error(f"Error in cleanup task: {e}", exc_info=True)
        
        self._cleanup_task = asyncio.create_task(cleanup_loop())
        logger.info("Started automatic cleanup task")
    
    def stop_cleanup_task(self) -> None:
        """Stop the automatic cleanup background task."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            logger.info("Stopped automatic cleanup task")
    
    def __repr__(self) -> str:
        """String representation of Session Manager."""
        return (
            f"SessionManager(sessions={len(self.sessions)}, "
            f"timeout={self.config.default_timeout_seconds}s)"
        )
    
    def __del__(self):
        """Cleanup on deletion."""
        self.stop_cleanup_task()
