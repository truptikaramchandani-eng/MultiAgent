"""Fuzzy Metadata Type Matcher for mapping user input to Salesforce metadata types."""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from .registry import MetadataTypeRegistry

logger = logging.getLogger(__name__)


class FuzzyMetadataMatcher:
    """Matches user input variations to official Salesforce metadata type names."""
    
    def __init__(self, registry: MetadataTypeRegistry):
        """Initialize the fuzzy matcher.
        
        Args:
            registry: Metadata type registry for validation
        """
        self.registry = registry
        self.common_aliases = self._load_aliases()
        logger.info("FuzzyMetadataMatcher initialized")
    
    def _load_aliases(self) -> Dict[str, str]:
        """Load common aliases for metadata types.
        
        Returns:
            Dictionary mapping aliases to official type names
        """
        return {
            # Plural forms
            "flows": "Flow",
            "apex classes": "ApexClass",
            "apex triggers": "ApexTrigger",
            "triggers": "ApexTrigger",
            "validation rules": "ValidationRule",
            "workflow rules": "WorkflowRule",
            "custom labels": "CustomLabel",
            "email templates": "EmailTemplate",
            "static resources": "StaticResource",
            "custom applications": "CustomApplication",
            "custom tabs": "CustomTab",
            "permission sets": "PermissionSet",
            "profiles": "Profile",
            "queues": "Queue",
            
            # Common abbreviations
            "lwc": "LightningComponentBundle",
            "aura": "AuraDefinitionBundle",
            "vf": "ApexPage",
            "visualforce": "ApexPage",
            "vf pages": "ApexPage",
            "visualforce pages": "ApexPage",
            
            # Alternative names
            "lightning web components": "LightningComponentBundle",
            "lightning components": "LightningComponentBundle",
            "aura components": "AuraDefinitionBundle",
            "platform events": "PlatformEventChannel",
            "connected apps": "ConnectedApp",
            "remote site settings": "RemoteSiteSetting",
            "named credentials": "NamedCredential",
            "custom permissions": "CustomPermission",
            "sharing rules": "SharingRules",
            "duplicate rules": "DuplicateRule",
            "matching rules": "MatchingRule",
            "reports": "Report",
            "dashboards": "Dashboard",
            "layouts": "Layout",
            "page layouts": "Layout",
            "record types": "RecordType",
            "custom settings": "CustomSettings",
            "custom metadata": "CustomMetadata",
            "custom metadata types": "CustomMetadata",
            
            # Single word variations
            "emailtemplates": "EmailTemplate",
            "emailtemplate": "EmailTemplate",
            "apexclasses": "ApexClass",
            "apexclass": "ApexClass",
            "apextriggers": "ApexTrigger",
            "apextrigger": "ApexTrigger",
            "validationrules": "ValidationRule",
            "validationrule": "ValidationRule",
            "workflowrules": "WorkflowRule",
            "workflowrule": "WorkflowRule",
            "customlabels": "CustomLabel",
            "customlabel": "CustomLabel",
            
            # Process-related
            "process builder": "ProcessDefinition",
            "process definitions": "ProcessDefinition",
            "processes": "ProcessDefinition",
            
            # Field-related
            "custom fields": "CustomField",
            "fields": "CustomField",
            
            # Object-related
            "custom objects": "CustomObject",
            "objects": "CustomObject",
            
            # Flow variations
            "flow definitions": "Flow",
            "process flows": "Flow",
            "screen flows": "Flow",
            "autolaunched flows": "Flow",
            "record triggered flows": "Flow",
            
            # Apex variations
            "apex": "ApexClass",
            "classes": "ApexClass",
        }
    
    def match(self, user_input: str) -> Optional[str]:
        """Match user input to official metadata type name.
        
        Args:
            user_input: User input string (e.g., "flows", "lwc", "apex classes")
            
        Returns:
            Official Salesforce metadata type name if match found, None otherwise
        """
        if not user_input:
            return None
        
        user_input_lower = user_input.lower().strip()
        
        # 1. Exact match (case-insensitive)
        for type_name in self.registry.get_all_types():
            if type_name.lower() == user_input_lower:
                logger.debug(f"Exact match: '{user_input}' -> '{type_name}'")
                return type_name
        
        # 2. Common alias match
        if user_input_lower in self.common_aliases:
            matched_type = self.common_aliases[user_input_lower]
            # Validate that the matched type exists in registry
            if matched_type in self.registry:
                logger.debug(f"Alias match: '{user_input}' -> '{matched_type}'")
                return matched_type
        
        # 3. Fuzzy string matching
        fuzzy_match = self._fuzzy_match(user_input_lower)
        if fuzzy_match:
            logger.debug(f"Fuzzy match: '{user_input}' -> '{fuzzy_match}'")
            return fuzzy_match
        
        logger.debug(f"No match found for: '{user_input}'")
        return None
    
    def _fuzzy_match(self, input_str: str, threshold: float = 0.7) -> Optional[str]:
        """Perform fuzzy string matching using Levenshtein distance.
        
        Args:
            input_str: Input string to match
            threshold: Similarity threshold (0.0-1.0)
            
        Returns:
            Best matching metadata type name if above threshold, None otherwise
        """
        best_match = None
        best_score = 0.0
        alternatives = []
        
        all_types = self.registry.get_all_types()
        
        # Check against all registered types
        for type_name in all_types:
            score = self._calculate_similarity(input_str, type_name.lower())
            
            if score > threshold:
                alternatives.append((type_name, score))
                if score > best_score:
                    best_score = score
                    best_match = type_name
        
        # Also check against alias keys for better matching
        for alias, type_name in self.common_aliases.items():
            if type_name in all_types:  # Only consider aliases for registered types
                score = self._calculate_similarity(input_str, alias)
                
                if score > threshold:
                    alternatives.append((type_name, score))
                    if score > best_score:
                        best_score = score
                        best_match = type_name
        
        # Log alternatives at DEBUG level
        if len(alternatives) > 1:
            alt_str = ", ".join([f"{name}({score:.2f})" for name, score in sorted(alternatives, key=lambda x: x[1], reverse=True)])
            logger.debug(f"Multiple fuzzy matches for '{input_str}': {alt_str}")
        
        return best_match
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings using Levenshtein distance.
        
        Args:
            str1: First string
            str2: Second string
            
        Returns:
            Similarity score between 0.0 and 1.0
        """
        if not str1 or not str2:
            return 0.0
        
        # Handle exact matches
        if str1 == str2:
            return 1.0
        
        # Handle substring matches (higher score)
        if str1 in str2 or str2 in str1:
            shorter = min(len(str1), len(str2))
            longer = max(len(str1), len(str2))
            return shorter / longer * 0.9  # Slightly less than exact match
        
        # Calculate Levenshtein distance
        distance = self._levenshtein_distance(str1, str2)
        max_len = max(len(str1), len(str2))
        
        if max_len == 0:
            return 1.0
        
        similarity = 1.0 - (distance / max_len)
        return max(0.0, similarity)
    
    def _levenshtein_distance(self, str1: str, str2: str) -> int:
        """Calculate Levenshtein distance between two strings.
        
        Args:
            str1: First string
            str2: Second string
            
        Returns:
            Levenshtein distance (number of edits needed)
        """
        if len(str1) < len(str2):
            return self._levenshtein_distance(str2, str1)
        
        if len(str2) == 0:
            return len(str1)
        
        previous_row = list(range(len(str2) + 1))
        for i, c1 in enumerate(str1):
            current_row = [i + 1]
            for j, c2 in enumerate(str2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
    
    def get_suggestions(self, user_input: str, max_suggestions: int = 5) -> List[str]:
        """Get suggestions for similar metadata types.
        
        Args:
            user_input: User input string
            max_suggestions: Maximum number of suggestions to return
            
        Returns:
            List of suggested metadata type names
        """
        if not user_input:
            return []
        
        user_input_lower = user_input.lower().strip()
        suggestions = []
        
        all_types = self.registry.get_all_types()
        
        # Calculate similarity scores for all types
        for type_name in all_types:
            score = self._calculate_similarity(user_input_lower, type_name.lower())
            if score > 0.3:  # Lower threshold for suggestions
                suggestions.append((type_name, score))
        
        # Also check aliases
        for alias, type_name in self.common_aliases.items():
            if type_name in all_types:
                score = self._calculate_similarity(user_input_lower, alias)
                if score > 0.3:
                    suggestions.append((type_name, score))
        
        # Remove duplicates and sort by score
        unique_suggestions = {}
        for type_name, score in suggestions:
            if type_name not in unique_suggestions or score > unique_suggestions[type_name]:
                unique_suggestions[type_name] = score
        
        # Sort by score and return top suggestions
        sorted_suggestions = sorted(unique_suggestions.items(), key=lambda x: x[1], reverse=True)
        return [type_name for type_name, _ in sorted_suggestions[:max_suggestions]]