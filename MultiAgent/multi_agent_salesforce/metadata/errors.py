"""Error handling utilities for metadata operations."""

from __future__ import annotations

import logging
from typing import List, Optional

logger = logging.getLogger(__name__)


class MetadataError(Exception):
    """Base exception for metadata operations."""
    
    def __init__(self, message: str, suggestions: Optional[List[str]] = None):
        """Initialize metadata error.
        
        Args:
            message: Error message
            suggestions: Optional list of suggested actions
        """
        super().__init__(message)
        self.message = message
        self.suggestions = suggestions or []
        
        # Log error with full stack trace
        logger.error(f"MetadataError: {message}", exc_info=True)


class MetadataTypeNotFoundError(MetadataError):
    """Exception raised when metadata type is not found."""
    
    def __init__(self, metadata_type: str, similar_types: Optional[List[str]] = None):
        """Initialize metadata type not found error.
        
        Args:
            metadata_type: The metadata type that was not found
            similar_types: Optional list of similar metadata types
        """
        message = f"Metadata type '{metadata_type}' not found in the org."
        
        suggestions = []
        if similar_types:
            suggestions.append(f"Did you mean one of these? {', '.join(similar_types[:5])}")
        suggestions.extend([
            "Check the spelling of the metadata type",
            "Use 'list metadata types' to see all available types",
            "Try using a more specific query"
        ])
        
        super().__init__(message, suggestions)
        self.metadata_type = metadata_type
        self.similar_types = similar_types or []


class AuthenticationError(MetadataError):
    """Exception raised when authentication fails."""
    
    def __init__(self, details: Optional[str] = None):
        """Initialize authentication error.
        
        Args:
            details: Optional error details
        """
        message = "Authentication failed. Unable to connect to Salesforce."
        if details:
            message += f" Details: {details}"
        
        suggestions = [
            "Check your Salesforce credentials (username, password, security token)",
            "Click 'Test Connection' to verify your credentials",
            "Ensure your security token is correct (check your email for reset token)",
            "Verify you're connecting to the correct org type (production vs sandbox)",
            "Check if your IP is whitelisted in Salesforce (if IP restrictions are enabled)"
        ]
        
        super().__init__(message, suggestions)


class RateLimitError(MetadataError):
    """Exception raised when API rate limit is exceeded."""
    
    def __init__(self, api_type: Optional[str] = None):
        """Initialize rate limit error.
        
        Args:
            api_type: Optional API type (Tooling, Metadata, etc.)
        """
        api_name = f"{api_type} API" if api_type else "API"
        message = f"{api_name} rate limit exceeded. Too many requests in a short time."
        
        suggestions = [
            "Wait a few minutes before trying again",
            "Reduce the frequency of your queries",
            "Use more specific queries to reduce API calls",
            "Check your org's API usage limits in Setup > System Overview",
            "Consider using bulk operations for large data sets"
        ]
        
        super().__init__(message, suggestions)


class NoResultsFoundError(MetadataError):
    """Exception raised when no results are found."""
    
    def __init__(self, metadata_type: str, object_name: Optional[str] = None):
        """Initialize no results found error.
        
        Args:
            metadata_type: The metadata type that was queried
            object_name: Optional object scope
        """
        if object_name:
            message = f"No {metadata_type} found for object '{object_name}'."
        else:
            message = f"No {metadata_type} found in the org."
        
        suggestions = []
        if object_name:
            suggestions.extend([
                f"Check if '{object_name}' is the correct object name",
                f"Verify that {metadata_type} exist for this object",
                f"Try querying all {metadata_type} without object scope"
            ])
        else:
            suggestions.extend([
                f"Verify that {metadata_type} exist in your org",
                "Try a different metadata type",
                "Check if you have permission to view this metadata type"
            ])
        
        super().__init__(message, suggestions)
        self.metadata_type = metadata_type
        self.object_name = object_name


class ObjectNotFoundError(MetadataError):
    """Exception raised when object is not found."""
    
    def __init__(self, object_name: str, available_objects: Optional[List[str]] = None):
        """Initialize object not found error.
        
        Args:
            object_name: The object name that was not found
            available_objects: Optional list of available objects
        """
        message = f"Object '{object_name}' not found in the org."
        
        suggestions = []
        if available_objects:
            # Find similar object names
            similar = [obj for obj in available_objects if object_name.lower() in obj.lower()]
            if similar:
                suggestions.append(f"Did you mean one of these? {', '.join(similar[:5])}")
        
        suggestions.extend([
            "Check the spelling of the object name",
            "Use 'list objects' to see all available objects",
            "Verify you have permission to access this object"
        ])
        
        super().__init__(message, suggestions)
        self.object_name = object_name
        self.available_objects = available_objects or []


class TimeoutError(MetadataError):
    """Exception raised when API call times out."""
    
    def __init__(self, operation: Optional[str] = None, timeout_seconds: int = 5):
        """Initialize timeout error.
        
        Args:
            operation: Optional operation that timed out
            timeout_seconds: Timeout duration in seconds
        """
        operation_text = f"{operation} " if operation else ""
        message = f"{operation_text}Request timed out after {timeout_seconds} seconds."
        
        suggestions = [
            "The org may be experiencing high load or slow performance",
            "Try a more specific query to reduce processing time",
            "Check your network connection",
            "Try again in a few moments",
            "If the issue persists, contact your Salesforce administrator"
        ]
        
        super().__init__(message, suggestions)


def format_error_message(error: Exception) -> str:
    """Format error message with suggestions for display.
    
    Args:
        error: Exception to format
        
    Returns:
        Formatted error message string
    """
    if isinstance(error, MetadataError):
        # Format MetadataError with suggestions
        lines = [f"❌ **Error:** {error.message}"]
        
        if error.suggestions:
            lines.append("\n**Suggested Actions:**")
            for i, suggestion in enumerate(error.suggestions, 1):
                lines.append(f"{i}. {suggestion}")
        
        return "\n".join(lines)
    else:
        # Format generic exception
        return f"❌ **Error:** {str(error)}"


def get_fuzzy_suggestions(input_text: str, available_options: List[str], max_suggestions: int = 5) -> List[str]:
    """Get fuzzy match suggestions for user input.
    
    Args:
        input_text: User input text
        available_options: List of available options to match against
        max_suggestions: Maximum number of suggestions to return
        
    Returns:
        List of suggested options
    """
    input_lower = input_text.lower()
    
    # Exact matches (case-insensitive)
    exact_matches = [opt for opt in available_options if opt.lower() == input_lower]
    if exact_matches:
        return exact_matches[:max_suggestions]
    
    # Starts with matches
    starts_with = [opt for opt in available_options if opt.lower().startswith(input_lower)]
    if starts_with:
        return starts_with[:max_suggestions]
    
    # Contains matches
    contains = [opt for opt in available_options if input_lower in opt.lower()]
    if contains:
        return contains[:max_suggestions]
    
    # Levenshtein distance-based fuzzy matching
    try:
        from difflib import get_close_matches
        fuzzy_matches = get_close_matches(input_text, available_options, n=max_suggestions, cutoff=0.6)
        return fuzzy_matches
    except ImportError:
        logger.warning("difflib not available for fuzzy matching")
        return []


def log_error_with_context(error: Exception, context: dict):
    """Log error with additional context information.
    
    Args:
        error: Exception to log
        context: Dictionary with context information
    """
    context_str = ", ".join(f"{k}={v}" for k, v in context.items())
    logger.error(f"Error occurred: {error} | Context: {context_str}", exc_info=True)
