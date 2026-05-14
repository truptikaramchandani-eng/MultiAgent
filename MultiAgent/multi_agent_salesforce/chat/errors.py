"""Error handling for unified chat.

This module provides standardized error handling and user-friendly
error messages for the chat system.

**Validates: Requirements 13.1-13.5**
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any


logger = logging.getLogger(__name__)


@dataclass
class ErrorResponse:
    """Standardized error response.
    
    **Validates: Requirements 13.1-13.5**
    
    Attributes:
        error_type: Category of error
        message: User-friendly explanation
        suggested_actions: Actionable next steps
        technical_details: Debug information (optional)
        timestamp: Error occurrence time
        session_id: Associated session ID
    """
    error_type: str
    message: str
    suggested_actions: List[str]
    technical_details: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    session_id: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "error_type": self.error_type,
            "message": self.message,
            "suggested_actions": self.suggested_actions,
            "technical_details": self.technical_details,
            "timestamp": self.timestamp.isoformat(),
            "session_id": self.session_id
        }
    
    def format_for_display(self) -> str:
        """Format error for user display."""
        formatted = f"❌ **{self.message}**\n\n"
        
        if self.suggested_actions:
            formatted += "**What you can do:**\n"
            for action in self.suggested_actions:
                formatted += f"- {action}\n"
        
        if self.technical_details:
            formatted += f"\n_Technical details: {self.technical_details}_"
        
        return formatted


# Custom exception classes
class SalesforceConnectionError(Exception):
    """Salesforce connection failure."""
    pass


class HandlerTimeoutError(Exception):
    """Handler processing timeout."""
    pass


class StorageError(Exception):
    """Database storage failure."""
    pass


class IntentClassificationError(Exception):
    """Intent classification failure."""
    pass


# Error mapping configuration
ERROR_MAPPINGS = {
    SalesforceConnectionError: {
        "type": "connection_error",
        "message": "Unable to connect to Salesforce org",
        "actions": [
            "Check your Salesforce credentials",
            "Verify security token is correct",
            "Click 'Reconnect' to try again",
            "Ensure your IP is whitelisted in Salesforce"
        ]
    },
    HandlerTimeoutError: {
        "type": "timeout_error",
        "message": "Request took too long to process",
        "actions": [
            "Try rephrasing your question",
            "Break complex requests into smaller parts",
            "Check your network connection"
        ]
    },
    StorageError: {
        "type": "storage_error",
        "message": "Failed to save chat history",
        "actions": [
            "Your message was processed but not saved",
            "Check disk space and permissions",
            "Try again in a moment"
        ]
    },
    IntentClassificationError: {
        "type": "classification_error",
        "message": "Unable to understand your request",
        "actions": [
            "Try rephrasing your question",
            "Be more specific about what you need",
            "Use keywords related to your task"
        ]
    },
    ConnectionError: {
        "type": "network_error",
        "message": "Network connection failed",
        "actions": [
            "Check your internet connection",
            "Verify firewall settings",
            "Try again in a moment"
        ]
    },
    TimeoutError: {
        "type": "timeout_error",
        "message": "Operation timed out",
        "actions": [
            "Try again with a simpler request",
            "Check your network connection",
            "Contact support if the issue persists"
        ]
    },
    ValueError: {
        "type": "validation_error",
        "message": "Invalid input provided",
        "actions": [
            "Check your input format",
            "Ensure all required fields are filled",
            "Try a different approach"
        ]
    },
    Exception: {
        "type": "unknown_error",
        "message": "An unexpected error occurred",
        "actions": [
            "Try your request again",
            "Refresh the page if the issue persists",
            "Contact support with the error details"
        ]
    }
}


def handle_error(
    error: Exception,
    context: Dict[str, Any] = None
) -> ErrorResponse:
    """Convert exception to user-friendly error response.
    
    **Validates: Requirements 13.1-13.5**
    
    Args:
        error: Exception that occurred
        context: Additional context (session_id, etc.)
        
    Returns:
        ErrorResponse with user-friendly information
    """
    context = context or {}
    session_id = context.get("session_id", "")
    
    # Find matching error mapping
    error_config = None
    for error_class, config in ERROR_MAPPINGS.items():
        if isinstance(error, error_class):
            error_config = config
            break
    
    # Use generic error if no specific mapping found
    if not error_config:
        error_config = ERROR_MAPPINGS[Exception]
    
    # Create error response
    error_response = ErrorResponse(
        error_type=error_config["type"],
        message=error_config["message"],
        suggested_actions=error_config["actions"],
        technical_details=str(error),
        session_id=session_id
    )
    
    # Log error
    logger.error(
        f"Error handled: type={error_response.error_type}, "
        f"session={session_id}, error={str(error)}",
        exc_info=True
    )
    
    return error_response


def create_error_response(
    error_type: str,
    message: str,
    suggested_actions: List[str],
    technical_details: Optional[str] = None,
    session_id: str = ""
) -> ErrorResponse:
    """Create a custom error response.
    
    Args:
        error_type: Error category
        message: User-friendly message
        suggested_actions: List of actionable steps
        technical_details: Optional debug info
        session_id: Associated session ID
        
    Returns:
        ErrorResponse instance
    """
    return ErrorResponse(
        error_type=error_type,
        message=message,
        suggested_actions=suggested_actions,
        technical_details=technical_details,
        session_id=session_id
    )
