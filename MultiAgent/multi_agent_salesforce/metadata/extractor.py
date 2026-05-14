"""LLM Metadata Type Extractor for extracting metadata types from natural language."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from .models import MetadataExtractionResult
from .registry import MetadataTypeRegistry

logger = logging.getLogger(__name__)


class LLMMetadataExtractor:
    """Extracts Salesforce metadata types from natural language queries using LLM."""
    
    def __init__(self, llm_client: Any, registry: MetadataTypeRegistry):
        """Initialize the LLM metadata extractor.
        
        Args:
            llm_client: LLM client with generate_json_with_fallback method
            registry: Metadata type registry for validation
        """
        self.llm_client = llm_client
        self.registry = registry
        logger.info("LLMMetadataExtractor initialized")
    
    def extract(self, query: str) -> MetadataExtractionResult:
        """Extract metadata type from natural language query.
        
        Args:
            query: User query in natural language
            
        Returns:
            MetadataExtractionResult with extracted type, object, and confidence
        """
        if not query or not query.strip():
            return MetadataExtractionResult(
                metadata_type=None,
                object_name=None,
                confidence=0.0,
                raw_extraction="Empty query"
            )
        
        try:
            # Get available types from registry
            available_types = self.registry.get_all_types()
            
            if not available_types:
                logger.warning("No metadata types available in registry")
                return MetadataExtractionResult(
                    metadata_type=None,
                    object_name=None,
                    confidence=0.0,
                    raw_extraction="No types in registry"
                )
            
            # Create LLM prompt
            system_prompt = self._create_system_prompt()
            user_prompt = self._create_user_prompt(query, available_types)
            
            # Call LLM with fallback
            response_data = self.llm_client.generate_json_with_fallback(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                fallback_payload={
                    "metadata_type": None,
                    "object_name": None,
                    "confidence": 0.0,
                    "reasoning": "LLM extraction failed"
                }
            )
            
            # Extract results
            metadata_type = response_data.get("metadata_type")
            object_name = response_data.get("object_name")
            confidence = float(response_data.get("confidence", 0.0))
            reasoning = response_data.get("reasoning", "")
            
            # Validate extracted type against registry
            if metadata_type and metadata_type not in self.registry:
                logger.debug(f"Extracted type '{metadata_type}' not found in registry")
                metadata_type = None
                confidence = 0.0
            
            # Apply confidence threshold
            if confidence < 0.3:
                logger.debug(f"Confidence {confidence:.2f} below threshold 0.3")
                metadata_type = None
                object_name = None
            
            result = MetadataExtractionResult(
                metadata_type=metadata_type,
                object_name=object_name,
                confidence=confidence,
                raw_extraction=f"Type: {metadata_type}, Object: {object_name}, Confidence: {confidence:.2f}, Reasoning: {reasoning}"
            )
            
            # Log extraction results
            if confidence < 0.5:
                logger.warning(f"Low confidence extraction: query='{query[:50]}...', result={result.metadata_type}, confidence={confidence:.2f}")
            else:
                logger.debug(f"Extracted metadata type: '{result.metadata_type}' with confidence {confidence:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"LLM extraction failed: {e}", exc_info=True)
            return MetadataExtractionResult(
                metadata_type=None,
                object_name=None,
                confidence=0.0,
                raw_extraction=f"Error: {str(e)}"
            )
    
    def _create_system_prompt(self) -> str:
        """Create system prompt for LLM.
        
        Returns:
            System prompt string
        """
        return """You are a Salesforce metadata expert. Your task is to extract the Salesforce metadata type and optional object scope from user queries.

You must analyze the user's natural language query and identify:
1. The Salesforce metadata type they want to see (e.g., "Flow", "ApexClass", "ValidationRule")
2. Optional object name if the query is object-specific (e.g., "Account", "Contact")
3. Your confidence level (0.0 to 1.0) in the extraction

Be precise and only extract metadata types that exist in the provided list. If you're unsure, lower your confidence score."""
    
    def _create_user_prompt(self, query: str, available_types: list) -> str:
        """Create user prompt for LLM.
        
        Args:
            query: User query
            available_types: List of available metadata types
            
        Returns:
            User prompt string
        """
        # Limit types list to avoid token limits (show most common ones)
        common_types = [
            "ApexClass", "ApexTrigger", "Flow", "LightningComponentBundle", 
            "AuraDefinitionBundle", "ApexPage", "ValidationRule", "WorkflowRule",
            "CustomLabel", "EmailTemplate", "StaticResource", "CustomApplication",
            "CustomTab", "CustomObject", "CustomField", "ProcessDefinition",
            "PlatformEventChannel", "ConnectedApp", "RemoteSiteSetting",
            "NamedCredential", "CustomPermission", "Queue", "SharingRules",
            "DuplicateRule", "MatchingRule", "Report", "Dashboard", "Layout",
            "RecordType", "PermissionSet", "Profile", "CustomSettings", "CustomMetadata"
        ]
        
        # Use common types if available, otherwise use all available types (limited)
        display_types = []
        for common_type in common_types:
            if common_type in available_types:
                display_types.append(common_type)
        
        # If we don't have enough common types, add others
        if len(display_types) < 10:
            for type_name in available_types:
                if type_name not in display_types:
                    display_types.append(type_name)
                if len(display_types) >= 20:  # Limit to avoid token issues
                    break
        
        types_list = ", ".join(display_types)
        
        return f"""Available metadata types in this Salesforce org:
{types_list}

User query: "{query}"

Analyze the query and extract:
1. The Salesforce metadata type name (must be from the list above)
2. Optional object name if query is object-specific (e.g., "validation rules for Account" → object_name: "Account")
3. Confidence score (0.0-1.0) based on how clear the query is

Examples:
- "show me all flows" → metadata_type: "Flow", object_name: null, confidence: 0.95
- "list apex classes" → metadata_type: "ApexClass", object_name: null, confidence: 0.9
- "validation rules for Account" → metadata_type: "ValidationRule", object_name: "Account", confidence: 0.85
- "get lwc components" → metadata_type: "LightningComponentBundle", object_name: null, confidence: 0.8

Return JSON:
{{
  "metadata_type": "Flow",
  "object_name": null,
  "confidence": 0.95,
  "reasoning": "Clear request for Flow metadata type"
}}"""
    
    def is_metadata_query(self, query: str, confidence_threshold: float = 0.3) -> bool:
        """Check if a query is asking for metadata.
        
        Args:
            query: User query
            confidence_threshold: Minimum confidence to consider as metadata query
            
        Returns:
            True if query is asking for metadata, False otherwise
        """
        result = self.extract(query)
        return result.confidence >= confidence_threshold and result.metadata_type is not None