"""Adaptive Metadata Formatter for displaying any Salesforce metadata type."""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any, Dict, List

from .models import MetadataFetchResult

logger = logging.getLogger(__name__)


class AdaptiveMetadataFormatter:
    """Adaptive formatter that works for any Salesforce metadata type without type-specific handlers."""
    
    def __init__(self):
        """Initialize the adaptive metadata formatter."""
        logger.info("AdaptiveMetadataFormatter initialized")
    
    def format(self, result: MetadataFetchResult) -> str:
        """Format metadata fetch result for display.
        
        Args:
            result: MetadataFetchResult with items and metadata
            
        Returns:
            Formatted string for display
        """
        if result.error:
            return f"❌ **Error fetching {result.metadata_type}**\n\n{result.error}"
        
        if result.count == 0:
            return f"ℹ️ **No {result.metadata_type} found**\n\nNo items were found in the org."
        
        # Format header
        header = self._format_header(result.metadata_type, result.count, result.source)
        
        # Format items (show first 20)
        items_to_show = result.items[:20]
        formatted_items = []
        
        for i, item in enumerate(items_to_show, 1):
            formatted_item = self._format_item(item, i)
            formatted_items.append(formatted_item)
        
        items_section = "\n\n".join(formatted_items)
        
        # Add pagination message if more items exist
        pagination_msg = ""
        if result.count > 20:
            pagination_msg = f"\n\n_Showing first 20 of {result.count} items_"
        
        # Combine all sections
        output = f"{header}\n\n{items_section}{pagination_msg}"
        
        logger.debug(f"Formatted {len(items_to_show)} {result.metadata_type} items for display")
        return output
    
    def _format_header(self, metadata_type: str, count: int, source: str) -> str:
        """Format header section.
        
        Args:
            metadata_type: Metadata type name
            count: Number of items
            source: Data source (cache, tooling_api, metadata_api, mock)
            
        Returns:
            Formatted header string
        """
        # Convert metadata type to display name
        display_name = self._format_field_name(metadata_type)
        
        # Determine source icon
        source_icons = {
            "cache": "💾",
            "tooling_api": "🔧",
            "metadata_api": "📦",
            "mock": "🧪"
        }
        source_icon = source_icons.get(source, "📊")
        
        # Format source name
        source_names = {
            "cache": "Cached",
            "tooling_api": "Tooling API",
            "metadata_api": "Metadata API",
            "mock": "Mock Data"
        }
        source_name = source_names.get(source, source.title())
        
        header = f"{source_icon} **{display_name}** ({count} items)\n"
        header += f"_Source: {source_name}_"
        
        return header
    
    def _format_item(self, item: Dict[str, Any], index: int) -> str:
        """Format a single metadata item.
        
        Args:
            item: Metadata item dictionary
            index: Item index for display
            
        Returns:
            Formatted item string
        """
        # Get title and identify the field used for it
        title_field, title_value = self._get_item_title_info(item)
        lines = [f"**{index}. {title_value}**"]
        
        # Add key fields (skip null values)
        for field_name, value in item.items():
            # Skip null/None values
            if value is None:
                continue
            
            # Skip internal/system fields and the field used for the title
            if field_name in ['attributes', 'Id', 'SystemModstamp', 'createdById', 'lastModifiedById', 'manageableState', 'namespacePrefix', 'type', title_field]:
                continue
            
            # Format field name and value
            formatted_name = self._format_field_name(field_name)
            formatted_value = self._format_field_value(field_name, value)
            
            # Skip empty formatted values
            if not formatted_value or formatted_value == "":
                continue
            
            lines.append(f"  - **{formatted_name}:** {formatted_value}")
        
        return "\n".join(lines)
    
    def _get_item_title_info(self, item: Dict[str, Any]) -> tuple[str, str]:
        """Get the title and the field name used for it.
        
        Returns:
            Tuple of (field_name, title_value)
        """
        name_fields = [
            'MasterLabel', 'Name', 'DeveloperName', 'ApiName', 
            'fullName', 'label', 'Label', 'fileName'
        ]
        
        for field in name_fields:
            if field in item and item[field]:
                return field, str(item[field])
        
        # Fallback
        for key, value in item.items():
            if isinstance(value, str) and value and key not in ['Id', 'attributes']:
                return key, value[:50]
        
        return "None", "Unnamed Item"

    def _get_item_title(self, item: Dict[str, Any]) -> str:
        _, title = self._get_item_title_info(item)
        return title
    
    def _format_field_name(self, field_name: str) -> str:
        """Convert field name from camelCase to Title Case.
        
        Args:
            field_name: Field name in camelCase
            
        Returns:
            Field name in Title Case
        """
        # Handle special cases
        special_cases = {
            'ApiVersion': 'API Version',
            'ApiName': 'API Name',
            'LWC': 'Lightning Web Component',
            'LengthWithoutComments': 'Length (No Comments)',
            'TableEnumOrId': 'Object',
            'UsageBeforeInsert': 'Before Insert',
            'UsageAfterInsert': 'After Insert',
            'UsageBeforeUpdate': 'Before Update',
            'UsageAfterUpdate': 'After Update',
            'UsageBeforeDelete': 'Before Delete',
            'UsageAfterDelete': 'After Delete',
            'UsageAfterUndelete': 'After Undelete',
            'IsValid': 'Valid',
            'IsActive': 'Active',
            'IsExposed': 'Exposed',
            'fullName': 'Full Name',
            'createdByName': 'Created By',
            'lastModifiedByName': 'Last Modified By'
        }
        
        if field_name in special_cases:
            return special_cases[field_name]
        
        # Convert camelCase to Title Case
        # Insert space before uppercase letters
        spaced = re.sub(r'([A-Z])', r' \1', field_name)
        
        # Title case and strip extra spaces
        title_cased = spaced.strip().title()
        
        return title_cased
    
    def _format_field_value(self, field_name: str, value: Any) -> str:
        """Format field value for display.
        
        Args:
            field_name: Field name for context
            value: Field value
            
        Returns:
            Formatted value string
        """
        # Handle None/null
        if value is None:
            return ""
        
        # Handle booleans
        if isinstance(value, bool):
            return self._format_boolean(field_name, value)
        
        # Handle timestamps/dates
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d %H:%M:%S')
        if isinstance(value, str) and self._is_timestamp(value):
            return self._format_timestamp(value)
        
        # Handle dictionaries (nested objects and OrderedDict)
        if isinstance(value, dict):
            # For nested objects, show key info only
            if 'Name' in value:
                return str(value['Name'])
            elif 'QualifiedApiName' in value:
                return str(value['QualifiedApiName'])
            elif 'fullName' in value:
                return str(value['fullName'])
            else:
                # Format as a clean comma-separated list of key=value
                return ", ".join([f"{k}={v}" for k, v in value.items() if v is not None])
        
        # Handle lists
        if isinstance(value, list):
            if len(value) == 0:
                return ""
            elif len(value) <= 3:
                return ", ".join(str(v) for v in value)
            else:
                return f"{', '.join(str(v) for v in value[:3])}, ... ({len(value)} total)"
        
        # Handle long strings (truncate)
        if isinstance(value, str) and len(value) > 100:
            return value[:100] + "..."
        
        # Default: convert to string
        return str(value)
    
    def _format_boolean(self, field_name: str, value: bool) -> str:
        """Format boolean value based on field name context.
        
        Args:
            field_name: Field name for context
            value: Boolean value
            
        Returns:
            Formatted boolean string
        """
        # Field names that should use Active/Inactive
        active_fields = ['active', 'isactive', 'status', 'isvalid', 'isenabled']
        
        field_lower = field_name.lower()
        
        if any(active_field in field_lower for active_field in active_fields):
            return "Active" if value else "Inactive"
        else:
            return "Yes" if value else "No"
    
    def _is_timestamp(self, value: str) -> bool:
        """Check if string value is a timestamp.
        
        Args:
            value: String value to check
            
        Returns:
            True if value is a timestamp
        """
        # Check for ISO 8601 format patterns
        timestamp_patterns = [
            r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',  # ISO 8601
            r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}',  # SQL datetime
        ]
        
        for pattern in timestamp_patterns:
            if re.match(pattern, value):
                return True
        
        return False
    
    def _format_timestamp(self, value: str) -> str:
        """Format timestamp to ISO 8601 format (YYYY-MM-DD HH:MM:SS).
        
        Args:
            value: Timestamp string
            
        Returns:
            Formatted timestamp string
        """
        try:
            # Try parsing common timestamp formats
            formats = [
                '%Y-%m-%dT%H:%M:%S.%f%z',  # ISO 8601 with timezone
                '%Y-%m-%dT%H:%M:%S%z',     # ISO 8601 without milliseconds
                '%Y-%m-%dT%H:%M:%S.%f',    # ISO 8601 without timezone
                '%Y-%m-%dT%H:%M:%S',       # ISO 8601 basic
                '%Y-%m-%d %H:%M:%S',       # SQL datetime
            ]
            
            parsed_dt = None
            for fmt in formats:
                try:
                    parsed_dt = datetime.strptime(value.replace('+0000', ''), fmt.replace('%z', ''))
                    break
                except ValueError:
                    continue
            
            if parsed_dt:
                # Format as YYYY-MM-DD HH:MM:SS
                return parsed_dt.strftime('%Y-%m-%d %H:%M:%S')
            else:
                # If parsing fails, return original value
                return value
                
        except Exception as e:
            logger.debug(f"Failed to parse timestamp '{value}': {e}")
            return value
