"""Unified Tool Implementations.

This module provides the actual implementations for all tools defined in tools.py.
All implementations are designed to be reusable across agents and the chat interface.
"""

from __future__ import annotations

import json
import logging
from typing import Dict, Any, List, Optional

from .salesforce_tool import authenticate, fetch_metadata as sf_fetch_metadata
from .metadata_helper import summarize_metadata

logger = logging.getLogger(__name__)


def format_metadata_for_display(metadata: Dict[str, Any]) -> str:
    """Format metadata for display.
    
    Args:
        metadata: Salesforce metadata
        
    Returns:
        Formatted string
    """
    custom_objects = metadata.get('custom_objects', [])
    standard_objects = metadata.get('standard_objects', [])
    summary = metadata.get('summary', {})
    
    output = f"""**Salesforce Org Metadata**

**Custom Objects:** {len(custom_objects)}
{', '.join(custom_objects) if custom_objects else '(None)'}

**Standard Objects:** {len(standard_objects)}
{', '.join(standard_objects[:10])}
{f'... and {len(standard_objects) - 10} more' if len(standard_objects) > 10 else ''}

**Total Fields:** {summary.get('total_fields', 0)}
**Total Relationships:** {summary.get('total_relationships', 0)}
"""
    return output


# ============================================================================
# SALESFORCE TOOL IMPLEMENTATIONS
# ============================================================================

def validate_salesforce_connection(
    username: str,
    password: str,
    security_token: Optional[str] = None,
    mode: str = "mock",
    org_type: str = "production"
) -> Dict[str, Any]:
    """Validate Salesforce connection.
    
    Args:
        username: Salesforce username
        password: Salesforce password
        security_token: Salesforce security token
        mode: Connection mode ('mock' or 'live')
        org_type: Org type ('production' or 'sandbox')
        
    Returns:
        Dict with connection status and details
    """
    try:
        success, message = authenticate(
            username=username,
            password=password,
            security_token=security_token,
            mode=mode,
            org_type=org_type
        )
        
        if success:
            return {
                "status": "success",
                "connected": True,
                "mode": mode,
                "org_type": org_type,
                "message": message,
                "username": username
            }
        else:
            return {
                "status": "error",
                "connected": False,
                "mode": mode,
                "org_type": org_type,
                "message": message,
                "error": "Validation failed"
            }
            
    except Exception as e:
        logger.error(f"Connection validation failed: {e}", exc_info=True)
        return {
            "status": "error",
            "connected": False,
            "mode": mode,
            "org_type": org_type,
            "message": f"Connection failed: {str(e)}",
            "error": str(e)
        }


def fetch_salesforce_metadata(
    username: str,
    password: str,
    security_token: Optional[str] = None,
    mode: str = "mock",
    org_type: str = "production",
    object_types: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Fetch Salesforce metadata.
    
    Args:
        username: Salesforce username
        password: Salesforce password
        security_token: Salesforce security token
        mode: Connection mode
        org_type: Org type ('production' or 'sandbox')
        object_types: List of object types to fetch (optional)
        
    Returns:
        Dict with metadata including objects, fields, and relationships
    """
    try:
        metadata = sf_fetch_metadata(
            username=username,
            password=password,
            security_token=security_token,
            mode=mode,
            org_type=org_type
        )
        
        # Filter by object types if specified
        if object_types:
            filtered_metadata = {
                "objects": [obj for obj in metadata.get("objects", []) if obj in object_types],
                "fields": {k: v for k, v in metadata.get("fields", {}).items() if k in object_types},
                "relationships": [
                    rel for rel in metadata.get("relationships", [])
                    if any(obj in rel for obj in object_types)
                ]
            }
            metadata = filtered_metadata
        
        # Add summary statistics
        metadata["summary"] = summarize_metadata(metadata)
        
        # Separate custom and standard objects
        custom_objects = [obj for obj in metadata.get("objects", []) if obj.endswith("__c")]
        standard_objects = [obj for obj in metadata.get("objects", []) if not obj.endswith("__c")]
        
        metadata["custom_objects"] = custom_objects
        metadata["standard_objects"] = standard_objects
        
        return {
            "status": "success",
            "metadata": metadata,
            "mode": mode,
            "org_type": org_type
        }
        
    except Exception as e:
        logger.error(f"Metadata fetch failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to fetch metadata: {str(e)}",
            "mode": mode,
            "org_type": org_type
        }


def describe_salesforce_object(
    username: str,
    password: str,
    security_token: Optional[str] = None,
    mode: str = "mock",
    object_name: str = ""
) -> Dict[str, Any]:
    """Describe a specific Salesforce object.
    
    Args:
        username: Salesforce username
        password: Salesforce password
        security_token: Salesforce security token
        mode: Connection mode
        object_name: Name of the object to describe
        
    Returns:
        Dict with object description
    """
    try:
        # Fetch all metadata first
        metadata = sf_fetch_metadata(
            username=username,
            password=password,
            security_token=security_token,
            mode=mode
        )
        
        # Find the specific object
        if object_name not in metadata.get("objects", []):
            return {
                "status": "error",
                "error": f"Object '{object_name}' not found",
                "available_objects": metadata.get("objects", [])
            }
        
        # Get object details
        fields = metadata.get("fields", {}).get(object_name, [])
        relationships = [
            rel for rel in metadata.get("relationships", [])
            if object_name in rel
        ]
        
        return {
            "status": "success",
            "object_name": object_name,
            "fields": fields,
            "field_count": len(fields),
            "relationships": relationships,
            "is_custom": object_name.endswith("__c"),
            "mode": mode
        }
        
    except Exception as e:
        logger.error(f"Object describe failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to describe object: {str(e)}"
        }


# ============================================================================
# RAG TOOL IMPLEMENTATIONS
# ============================================================================

def query_knowledge_base(
    query: str,
    top_k: int = 5,
    similarity_threshold: float = 0.7
) -> Dict[str, Any]:
    """Query the RAG knowledge base.
    
    Args:
        query: Search query
        top_k: Number of results to return
        similarity_threshold: Minimum similarity score
        
    Returns:
        Dict with query results
    """
    try:
        from knowledge_base.retriever import RAGTool, RAGToolConfig
        from knowledge_base.retriever.rag_engine import RAGEngineConfig
        from knowledge_base.vector_store.chroma_store import VectorStoreConfig
        
        # Initialize RAG tool
        config = RAGToolConfig(
            rag_engine_config=RAGEngineConfig(
                vector_store_config=VectorStoreConfig(
                    persist_directory="knowledge_base/vector_store/",
                    collection_name="salesforce_knowledge"
                ),
                default_top_k=top_k,
                default_similarity_threshold=similarity_threshold
            )
        )
        
        rag_tool = RAGTool(config=config)
        
        # Query the knowledge base
        results = rag_tool.query(
            query=query,
            top_k=top_k,
            similarity_threshold=similarity_threshold
        )
        
        return {
            "status": "success",
            "query": query,
            "results": results,
            "num_results": len(results),
            "top_k": top_k,
            "similarity_threshold": similarity_threshold
        }
        
    except Exception as e:
        logger.error(f"RAG query failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to query knowledge base: {str(e)}",
            "query": query
        }


def get_rag_context(
    topic: str,
    max_tokens: int = 1000
) -> Dict[str, Any]:
    """Get contextual information from knowledge base.
    
    Args:
        topic: Topic to get context for
        max_tokens: Maximum tokens to return
        
    Returns:
        Dict with context information
    """
    try:
        # Query knowledge base for the topic
        results = query_knowledge_base(
            query=topic,
            top_k=3,
            similarity_threshold=0.6
        )
        
        if results["status"] != "success":
            return results
        
        # Combine results into context
        context_parts = []
        total_tokens = 0
        
        for result in results.get("results", []):
            content = result.get("content", "")
            # Rough token estimation (4 chars per token)
            tokens = len(content) // 4
            
            if total_tokens + tokens > max_tokens:
                break
            
            context_parts.append(content)
            total_tokens += tokens
        
        context = "\n\n".join(context_parts)
        
        return {
            "status": "success",
            "topic": topic,
            "context": context,
            "num_sources": len(context_parts),
            "estimated_tokens": total_tokens
        }
        
    except Exception as e:
        logger.error(f"RAG context retrieval failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to get context: {str(e)}",
            "topic": topic
        }


# ============================================================================
# REQUIREMENT ANALYSIS TOOL IMPLEMENTATIONS
# ============================================================================

def extract_requirement_sections(text: str) -> Dict[str, Any]:
    """Extract structured requirement sections from text.
    
    Args:
        text: Raw requirement text
        
    Returns:
        Dict with extracted sections
    """
    try:
        from shared_tools import llm_client
        
        response_data = llm_client.generate_json_with_fallback(
            system_prompt="You are a requirements analyst. Extract structured sections from requirement text.",
            user_prompt=f"""Analyze the following requirement text and extract structured sections.

Requirement Text:
{text}

Extract and return a JSON object with the following structure:
{{
    "business_requirements": ["list of business requirements"],
    "functional_requirements": ["list of functional requirements"],
    "users": ["list of user types/roles"],
    "entities": ["list of data entities/objects"],
    "inputs": ["list of inputs"],
    "outputs": ["list of outputs"]
}}""",
            fallback_payload={
                "business_requirements": [],
                "functional_requirements": [],
                "users": [],
                "entities": [],
                "inputs": [],
                "outputs": []
            }
        )
        
        return {
            "status": "success",
            "sections": response_data
        }
        
    except Exception as e:
        logger.error(f"Requirement extraction failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to extract requirements: {str(e)}"
        }


def validate_requirements(requirements: Dict[str, Any]) -> Dict[str, Any]:
    """Validate requirements for completeness and clarity.
    
    Args:
        requirements: Requirements object
        
    Returns:
        Dict with validation results
    """
    try:
        issues = []
        suggestions = []
        
        # Check for business requirements
        business_reqs = requirements.get("business_requirements", [])
        if not business_reqs:
            issues.append("No business requirements specified")
            suggestions.append("Add at least one business requirement")
        
        # Check for functional requirements
        functional_reqs = requirements.get("functional_requirements", [])
        if not functional_reqs:
            issues.append("No functional requirements specified")
            suggestions.append("Add at least one functional requirement")
        
        # Check for clarity
        for req in business_reqs + functional_reqs:
            if len(req) < 10:
                issues.append(f"Requirement too brief: '{req}'")
                suggestions.append("Provide more detailed requirements")
        
        is_valid = len(issues) == 0
        
        return {
            "status": "success",
            "is_valid": is_valid,
            "issues": issues,
            "suggestions": suggestions,
            "completeness_score": 1.0 if is_valid else 0.5
        }
        
    except Exception as e:
        logger.error(f"Requirement validation failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to validate requirements: {str(e)}"
        }


# ============================================================================
# SCOPE ANALYSIS TOOL IMPLEMENTATIONS
# ============================================================================

def analyze_scope(
    requirements: Dict[str, Any],
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Analyze project scope.
    
    Args:
        requirements: Requirements object
        metadata: Salesforce metadata (optional)
        
    Returns:
        Dict with scope analysis
    """
    try:
        from shared_tools import llm_client
        
        response_data = llm_client.generate_json_with_fallback(
            system_prompt="You are a project scope analyst. Analyze requirements and determine project scope.",
            user_prompt=f"""Analyze the following requirements and determine project scope.

Requirements:
{json.dumps(requirements, indent=2)}

{"Salesforce Metadata:" if metadata else ""}
{json.dumps(metadata, indent=2) if metadata else ""}

Provide a scope analysis with:
1. In Scope: What will be delivered
2. Out of Scope: What will NOT be delivered
3. Assumptions: What we're assuming
4. Constraints: Technical or business constraints

Return as JSON:
{{
    "in_scope": ["list of in-scope items"],
    "out_of_scope": ["list of out-of-scope items"],
    "assumptions": ["list of assumptions"],
    "constraints": ["list of constraints"]
}}""",
            fallback_payload={
                "in_scope": [],
                "out_of_scope": [],
                "assumptions": [],
                "constraints": []
            }
        )
        
        return {
            "status": "success",
            "scope": response_data
        }
        
    except Exception as e:
        logger.error(f"Scope analysis failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to analyze scope: {str(e)}"
        }


# ============================================================================
# SOLUTION DESIGN TOOL IMPLEMENTATIONS
# ============================================================================

def design_solution_architecture(
    requirements: Dict[str, Any],
    scope: Dict[str, Any],
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Design solution architecture.
    
    Args:
        requirements: Requirements object
        scope: Scope analysis object
        metadata: Salesforce metadata (optional)
        
    Returns:
        Dict with solution design
    """
    try:
        from shared_tools import llm_client
        
        response_data = llm_client.generate_json_with_fallback(
            system_prompt="You are a Salesforce solution architect. Design technical solutions based on requirements.",
            user_prompt=f"""Design a Salesforce solution architecture based on the following:

Requirements:
{json.dumps(requirements, indent=2)}

Scope:
{json.dumps(scope, indent=2)}

{"Salesforce Metadata:" if metadata else ""}
{json.dumps(metadata, indent=2) if metadata else ""}

Design a solution with:
1. LWC Components
2. Apex Classes
3. Flows
4. Data Model (objects and fields)

Return as JSON:
{{
    "architecture": {{
        "lwc": ["list of LWC components with descriptions"],
        "apex": ["list of Apex classes with descriptions"],
        "flows": ["list of Flows with descriptions"]
    }},
    "data_model": ["list of objects/fields needed"]
}}""",
            fallback_payload={
                "architecture": {
                    "lwc": [],
                    "apex": [],
                    "flows": []
                },
                "data_model": []
            }
        )
        
        return {
            "status": "success",
            "design": response_data
        }
        
    except Exception as e:
        logger.error(f"Solution design failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to design solution: {str(e)}"
        }


# ============================================================================
# UTILITY TOOL IMPLEMENTATIONS
# ============================================================================

def format_metadata_summary(
    metadata: Dict[str, Any],
    format: str = "markdown"
) -> Dict[str, Any]:
    """Format metadata into human-readable summary.
    
    Args:
        metadata: Salesforce metadata
        format: Output format (markdown, text, json)
        
    Returns:
        Dict with formatted summary
    """
    try:
        if format == "json":
            return {
                "status": "success",
                "summary": json.dumps(metadata, indent=2)
            }
        
        summary = format_metadata_for_display(metadata)
        
        return {
            "status": "success",
            "summary": summary,
            "format": format
        }
        
    except Exception as e:
        logger.error(f"Metadata formatting failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to format metadata: {str(e)}"
        }


def validate_json_structure(
    data: Dict[str, Any],
    schema: Dict[str, Any]
) -> Dict[str, Any]:
    """Validate JSON structure against schema.
    
    Args:
        data: JSON data to validate
        schema: Expected schema
        
    Returns:
        Dict with validation results
    """
    try:
        # Simple validation - check required fields
        required_fields = schema.get("required", [])
        missing_fields = [field for field in required_fields if field not in data]
        
        is_valid = len(missing_fields) == 0
        
        return {
            "status": "success",
            "is_valid": is_valid,
            "missing_fields": missing_fields,
            "message": "Valid" if is_valid else f"Missing fields: {', '.join(missing_fields)}"
        }
        
    except Exception as e:
        logger.error(f"JSON validation failed: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "message": f"Failed to validate JSON: {str(e)}"
        }


# ============================================================================
# TOOL DISPATCHER
# ============================================================================

TOOL_IMPLEMENTATIONS = {
    # Salesforce tools
    "validate_salesforce_connection": validate_salesforce_connection,
    "fetch_salesforce_metadata": fetch_salesforce_metadata,
    "describe_salesforce_object": describe_salesforce_object,
    
    # RAG tools
    "query_knowledge_base": query_knowledge_base,
    "get_rag_context": get_rag_context,
    
    # Requirement tools
    "extract_requirement_sections": extract_requirement_sections,
    "validate_requirements": validate_requirements,
    
    # Scope tools
    "analyze_scope": analyze_scope,
    
    # Solution tools
    "design_solution_architecture": design_solution_architecture,
    
    # Utility tools
    "format_metadata_summary": format_metadata_summary,
    "validate_json_structure": validate_json_structure
}


def execute_tool(tool_name: str, **kwargs) -> Dict[str, Any]:
    """Execute a tool by name.
    
    Args:
        tool_name: Name of the tool to execute
        **kwargs: Tool arguments
        
    Returns:
        Tool execution result
    """
    if tool_name not in TOOL_IMPLEMENTATIONS:
        return {
            "status": "error",
            "error": f"Tool '{tool_name}' not found",
            "available_tools": list(TOOL_IMPLEMENTATIONS.keys())
        }
    
    try:
        tool_func = TOOL_IMPLEMENTATIONS[tool_name]
        result = tool_func(**kwargs)
        return result
    except Exception as e:
        logger.error(f"Tool execution failed: {tool_name}", exc_info=True)
        return {
            "status": "error",
            "tool": tool_name,
            "error": str(e),
            "message": f"Tool execution failed: {str(e)}"
        }
