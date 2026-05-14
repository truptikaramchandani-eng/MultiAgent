"""Metadata Type Registry for dynamic Salesforce metadata type discovery."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict, List, Optional

try:
    from simple_salesforce import Salesforce
except ImportError:
    Salesforce = None

from .models import MetadataTypeInfo

logger = logging.getLogger(__name__)


class MetadataTypeRegistry:
    """Registry for dynamically discovered Salesforce metadata types."""
    
    def __init__(self, sf_client: Optional[Salesforce] = None):
        """Initialize the metadata type registry.
        
        Args:
            sf_client: Salesforce client instance (optional)
        """
        self.sf_client = sf_client
        self.types: Dict[str, MetadataTypeInfo] = {}
        self.last_refresh: Optional[datetime] = None
        
        # Tooling API types (code-related metadata)
        self.tooling_api_types = {
            "ApexClass", "ApexTrigger", "Flow", "LightningComponentBundle",
            "AuraDefinitionBundle", "ApexPage", "ApexComponent", "StaticResource",
            "CustomApplication", "CustomTab", "CustomObject", "CustomField",
            "ValidationRule", "WorkflowRule", "ProcessDefinition"
        }
        
        # Default minimal type list for fallback
        self.default_types = [
            MetadataTypeInfo("ApexClass", "ApexClass", "classes", "cls", False, "tooling"),
            MetadataTypeInfo("ApexTrigger", "ApexTrigger", "triggers", "trigger", False, "tooling"),
            MetadataTypeInfo("Flow", "Flow", "flows", "flow", False, "tooling"),
            MetadataTypeInfo("LightningComponentBundle", "LightningComponentBundle", "lwc", "", True, "tooling"),
            MetadataTypeInfo("AuraDefinitionBundle", "AuraDefinitionBundle", "aura", "", True, "tooling"),
            MetadataTypeInfo("ApexPage", "ApexPage", "pages", "page", False, "tooling"),
            MetadataTypeInfo("ValidationRule", "ValidationRule", "objects", "", False, "metadata"),
            MetadataTypeInfo("WorkflowRule", "WorkflowRule", "workflows", "workflow", False, "metadata"),
            MetadataTypeInfo("CustomLabel", "CustomLabel", "labels", "labels", False, "metadata"),
            MetadataTypeInfo("EmailTemplate", "EmailTemplate", "email", "email", True, "metadata"),
        ]
        
        # Auto-load default types on initialization
        self._load_default_types()
        
        logger.info(f"MetadataTypeRegistry initialized with {len(self.types)} default types")
    
    def refresh(self) -> None:
        """Refresh the registry by calling describeMetadata() API."""
        logger.info("Refreshing metadata type registry")
        
        if not self.sf_client:
            logger.warning("No Salesforce client available, using default types")
            self._load_default_types()
            return
        
        try:
            # Call describeMetadata() API
            if hasattr(self.sf_client, 'mdapi') and hasattr(self.sf_client.mdapi, 'describe'):
                describe_result = self.sf_client.mdapi.describe()
                self._process_describe_result(describe_result)
                self.last_refresh = datetime.now()
                logger.info(f"Successfully refreshed registry with {len(self.types)} metadata types")
            else:
                logger.warning("Salesforce client does not support mdapi.describe(), using default types")
                self._load_default_types()
                
        except Exception as e:
            logger.error(f"Failed to refresh metadata registry: {e}", exc_info=True)
            logger.info("Falling back to default metadata types")
            self._load_default_types()
    
    def _process_describe_result(self, describe_result: Dict) -> None:
        """Process the describeMetadata() API result."""
        metadata_objects = describe_result.get('metadataObjects', [])
        
        for metadata_obj in metadata_objects:
            xml_name = metadata_obj.get('xmlName', '')
            directory_name = metadata_obj.get('directoryName', '')
            suffix = metadata_obj.get('suffix', '')
            in_folder = metadata_obj.get('inFolder', False)
            child_xml_names = metadata_obj.get('childXmlNames', [])
            
            # Determine API method based on type name
            api_method = "tooling" if xml_name in self.tooling_api_types else "metadata"
            
            type_info = MetadataTypeInfo(
                name=xml_name,
                xml_name=xml_name,
                directory_name=directory_name,
                suffix=suffix,
                in_folder=in_folder,
                api_method=api_method,
                child_xml_names=child_xml_names if child_xml_names else None
            )
            
            self.types[xml_name] = type_info
    
    def _load_default_types(self) -> None:
        """Load default metadata types as fallback."""
        self.types.clear()
        for type_info in self.default_types:
            self.types[type_info.name] = type_info
        self.last_refresh = datetime.now()
    
    def get_type_info(self, type_name: str) -> Optional[MetadataTypeInfo]:
        """Get metadata type information.
        
        Args:
            type_name: Name of the metadata type
            
        Returns:
            MetadataTypeInfo if found, None otherwise
        """
        return self.types.get(type_name)
    
    def get_all_types(self) -> List[str]:
        """Get list of all available metadata type names.
        
        Returns:
            List of metadata type names
        """
        return list(self.types.keys())
    
    def is_tooling_api_type(self, type_name: str) -> bool:
        """Check if a metadata type uses Tooling API.
        
        Args:
            type_name: Name of the metadata type
            
        Returns:
            True if type uses Tooling API, False if it uses Metadata API
        """
        type_info = self.get_type_info(type_name)
        if type_info:
            return type_info.api_method == "tooling"
        
        # Fallback to hardcoded list if type not found
        return type_name in self.tooling_api_types
    
    def __len__(self) -> int:
        """Return number of registered metadata types."""
        return len(self.types)
    
    def __contains__(self, type_name: str) -> bool:
        """Check if a metadata type is registered."""
        return type_name in self.types