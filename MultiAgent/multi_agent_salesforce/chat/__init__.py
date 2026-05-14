"""Unified Intelligent Chat components.

This package contains all components for the unified chat interface:
- Data models (Message, ChatSession, IntentResult, HandlerResponse)
- Chat history storage (ChatHistoryStore)
- Session management (ChatSessionManager)
- Query routing (QueryRouter)
- Intent handlers (Salesforce, Requirements, Knowledge Base, General Q&A)
- Chat interface UI (ChatInterface)
- Error handling (ErrorResponse, handle_error)
"""

from .models import Message, ChatSession, IntentResult, HandlerResponse
from .storage import ChatHistoryStore
from .session_manager import ChatSessionManager
from .router import QueryRouter
from .interface import ChatInterface
from .errors import ErrorResponse, handle_error
from .handlers import (
    SalesforceMetadataHandler,
    RequirementAnalysisHandler,
    KnowledgeBaseHandler,
    GeneralQAHandler
)

__all__ = [
    "Message",
    "ChatSession",
    "IntentResult",
    "HandlerResponse",
    "ChatHistoryStore",
    "ChatSessionManager",
    "QueryRouter",
    "ChatInterface",
    "ErrorResponse",
    "handle_error",
    "SalesforceMetadataHandler",
    "RequirementAnalysisHandler",
    "KnowledgeBaseHandler",
    "GeneralQAHandler",
]
