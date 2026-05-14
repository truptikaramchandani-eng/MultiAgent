"""Shared tools module.

This module provides shared utilities and tools used across the multi-agent system.
"""

from .embedding_tool import EmbeddingGenerator, Embedding, create_embedding_generator
from .document_parser import parse_requirement_document, parse_requirement_text
from .tools import (
    ALL_TOOLS,
    SALESFORCE_TOOLS,
    RAG_TOOLS,
    REQUIREMENT_TOOLS,
    SCOPE_TOOLS,
    SOLUTION_TOOLS,
    UTILITY_TOOLS,
    get_tools_by_category,
    get_tool_by_name
)
from .tools_impl import (
    execute_tool,
    validate_salesforce_connection,
    fetch_salesforce_metadata,
    describe_salesforce_object,
    query_knowledge_base,
    get_rag_context,
    extract_requirement_sections,
    validate_requirements,
    analyze_scope,
    design_solution_architecture,
    format_metadata_summary,
    validate_json_structure
)

__all__ = [
    # Embedding tools
    'EmbeddingGenerator',
    'Embedding',
    'create_embedding_generator',
    
    # Tool definitions
    'ALL_TOOLS',
    'SALESFORCE_TOOLS',
    'RAG_TOOLS',
    'REQUIREMENT_TOOLS',
    'SCOPE_TOOLS',
    'SOLUTION_TOOLS',
    'UTILITY_TOOLS',
    'get_tools_by_category',
    'get_tool_by_name',
    
    # Tool implementations
    'execute_tool',
    'validate_salesforce_connection',
    'fetch_salesforce_metadata',
    'describe_salesforce_object',
    'query_knowledge_base',
    'get_rag_context',
    'extract_requirement_sections',
    'validate_requirements',
    'analyze_scope',
    'design_solution_architecture',
    'format_metadata_summary',
    'validate_json_structure',
    'parse_requirement_document',
    'parse_requirement_text'
]

