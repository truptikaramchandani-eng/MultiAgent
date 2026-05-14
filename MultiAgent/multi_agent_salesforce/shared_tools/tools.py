"""Unified Tool Definitions for All Agents.

This module provides consolidated tool definitions that can be used across
all agents (requirement, scope, solution, RAG) and the unified chat interface.

All tools are designed to be reusable and consistent.
"""

from typing import List, Dict, Any


# ============================================================================
# SALESFORCE TOOLS
# ============================================================================

SALESFORCE_TOOLS = [
    {
        "name": "validate_salesforce_connection",
        "description": (
            "Validate Salesforce connection credentials and test connectivity. "
            "Returns connection status and any error messages."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Salesforce username/email"
                },
                "password": {
                    "type": "string",
                    "description": "Salesforce password"
                },
                "security_token": {
                    "type": "string",
                    "description": "Salesforce security token (optional for mock mode)"
                },
                "mode": {
                    "type": "string",
                    "enum": ["mock", "live"],
                    "description": "Connection mode: 'mock' for testing, 'live' for real Salesforce"
                }
            },
            "required": ["username", "password", "mode"]
        }
    },
    {
        "name": "fetch_salesforce_metadata",
        "description": (
            "Fetch metadata from Salesforce org including objects, fields, and relationships. "
            "Supports both standard and custom objects."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Salesforce username/email"
                },
                "password": {
                    "type": "string",
                    "description": "Salesforce password"
                },
                "security_token": {
                    "type": "string",
                    "description": "Salesforce security token"
                },
                "mode": {
                    "type": "string",
                    "enum": ["mock", "live"],
                    "description": "Connection mode"
                },
                "object_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of object types to fetch (e.g., ['Account', 'Contact']). If empty, fetches all standard objects."
                }
            },
            "required": ["username", "password", "mode"]
        }
    },
    {
        "name": "describe_salesforce_object",
        "description": (
            "Get detailed description of a specific Salesforce object including "
            "all fields, relationships, and metadata."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Salesforce username/email"
                },
                "password": {
                    "type": "string",
                    "description": "Salesforce password"
                },
                "security_token": {
                    "type": "string",
                    "description": "Salesforce security token"
                },
                "mode": {
                    "type": "string",
                    "enum": ["mock", "live"],
                    "description": "Connection mode"
                },
                "object_name": {
                    "type": "string",
                    "description": "Name of the Salesforce object to describe (e.g., 'Account', 'Contact')"
                }
            },
            "required": ["username", "password", "mode", "object_name"]
        }
    }
]


# ============================================================================
# RAG (KNOWLEDGE BASE) TOOLS
# ============================================================================

RAG_TOOLS = [
    {
        "name": "query_knowledge_base",
        "description": (
            "Query the RAG knowledge base for relevant Salesforce documentation, "
            "best practices, and technical information. Returns relevant documents "
            "with similarity scores."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query or question"
                },
                "top_k": {
                    "type": "integer",
                    "description": "Number of top results to return (default: 5)",
                    "default": 5
                },
                "similarity_threshold": {
                    "type": "number",
                    "description": "Minimum similarity score threshold (0.0 to 1.0, default: 0.7)",
                    "default": 0.7
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "get_rag_context",
        "description": (
            "Get contextual information from the knowledge base for a specific topic. "
            "Useful for enriching agent responses with relevant documentation."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "The topic or concept to get context for"
                },
                "max_tokens": {
                    "type": "integer",
                    "description": "Maximum number of tokens to return (default: 1000)",
                    "default": 1000
                }
            },
            "required": ["topic"]
        }
    }
]


# ============================================================================
# REQUIREMENT ANALYSIS TOOLS
# ============================================================================

REQUIREMENT_TOOLS = [
    {
        "name": "extract_requirement_sections",
        "description": (
            "Extract structured requirement sections from raw text including "
            "business requirements, functional requirements, users, entities, "
            "inputs, and outputs."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "The raw requirement text to analyze"
                }
            },
            "required": ["text"]
        }
    },
    {
        "name": "validate_requirements",
        "description": (
            "Validate requirements for completeness, clarity, and feasibility. "
            "Returns validation results with suggestions for improvement."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "requirements": {
                    "type": "object",
                    "description": "Requirements object with business_requirements and functional_requirements"
                }
            },
            "required": ["requirements"]
        }
    }
]


# ============================================================================
# SCOPE ANALYSIS TOOLS
# ============================================================================

SCOPE_TOOLS = [
    {
        "name": "analyze_scope",
        "description": (
            "Analyze project scope to determine what's in scope, out of scope, "
            "assumptions, and constraints."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "requirements": {
                    "type": "object",
                    "description": "Requirements object"
                },
                "metadata": {
                    "type": "object",
                    "description": "Salesforce org metadata"
                }
            },
            "required": ["requirements"]
        }
    }
]


# ============================================================================
# SOLUTION DESIGN TOOLS
# ============================================================================

SOLUTION_TOOLS = [
    {
        "name": "design_solution_architecture",
        "description": (
            "Design solution architecture including LWC components, Apex classes, "
            "Flows, and data model based on requirements and scope."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "requirements": {
                    "type": "object",
                    "description": "Requirements object"
                },
                "scope": {
                    "type": "object",
                    "description": "Scope analysis object"
                },
                "metadata": {
                    "type": "object",
                    "description": "Salesforce org metadata"
                }
            },
            "required": ["requirements", "scope"]
        }
    }
]


# ============================================================================
# UTILITY TOOLS
# ============================================================================

UTILITY_TOOLS = [
    {
        "name": "format_metadata_summary",
        "description": (
            "Format Salesforce metadata into a human-readable summary. "
            "Useful for displaying metadata to users."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "metadata": {
                    "type": "object",
                    "description": "Salesforce metadata object"
                },
                "format": {
                    "type": "string",
                    "enum": ["markdown", "text", "json"],
                    "description": "Output format (default: markdown)",
                    "default": "markdown"
                }
            },
            "required": ["metadata"]
        }
    },
    {
        "name": "validate_json_structure",
        "description": (
            "Validate that a JSON structure matches expected schema. "
            "Useful for validating agent outputs."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "data": {
                    "type": "object",
                    "description": "JSON data to validate"
                },
                "schema": {
                    "type": "object",
                    "description": "Expected JSON schema"
                }
            },
            "required": ["data", "schema"]
        }
    }
]


# ============================================================================
# CONSOLIDATED TOOL REGISTRY
# ============================================================================

ALL_TOOLS = (
    SALESFORCE_TOOLS +
    RAG_TOOLS +
    REQUIREMENT_TOOLS +
    SCOPE_TOOLS +
    SOLUTION_TOOLS +
    UTILITY_TOOLS
)


def get_tools_by_category(category: str) -> List[Dict[str, Any]]:
    """Get tools by category.
    
    Args:
        category: Tool category (salesforce, rag, requirement, scope, solution, utility, all)
        
    Returns:
        List of tool definitions
    """
    category_map = {
        "salesforce": SALESFORCE_TOOLS,
        "rag": RAG_TOOLS,
        "requirement": REQUIREMENT_TOOLS,
        "scope": SCOPE_TOOLS,
        "solution": SOLUTION_TOOLS,
        "utility": UTILITY_TOOLS,
        "all": ALL_TOOLS
    }
    
    return category_map.get(category.lower(), [])


def get_tool_by_name(tool_name: str) -> Dict[str, Any] | None:
    """Get tool definition by name.
    
    Args:
        tool_name: Name of the tool
        
    Returns:
        Tool definition or None if not found
    """
    for tool in ALL_TOOLS:
        if tool["name"] == tool_name:
            return tool
    return None
