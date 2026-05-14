"""Generic Metadata Fetcher for retrieving any Salesforce metadata type."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List, Optional

try:
    from simple_salesforce import Salesforce
except ImportError:
    Salesforce = None

from .models import MetadataFetchResult
from .registry import MetadataTypeRegistry
from .cache import MetadataCache

logger = logging.getLogger(__name__)


class GenericMetadataFetcher:
    """Generic fetcher that works for any Salesforce metadata type."""
    
    def __init__(self, sf_client: Optional[Salesforce], registry: MetadataTypeRegistry, cache: MetadataCache):
        """Initialize the generic metadata fetcher.
        
        Args:
            sf_client: Salesforce client instance (optional for mock mode)
            registry: Metadata type registry
            cache: Metadata cache
        """
        self.sf_client = sf_client
        self.registry = registry
        self.cache = cache
        logger.info("GenericMetadataFetcher initialized")
    
    def fetch(self, metadata_type: str, object_name: Optional[str] = None, mode: str = "live", org_id: str = "default") -> MetadataFetchResult:
        """Fetch metadata of specified type.
        
        Args:
            metadata_type: Salesforce metadata type name
            object_name: Optional object scope
            mode: Fetch mode ("live" or "mock")
            org_id: Organization ID for caching
            
        Returns:
            MetadataFetchResult with fetched items and metadata
        """
        start_time = time.time()
        
        try:
            # Check cache first
            cache_key = self.cache.generate_cache_key(org_id, metadata_type, object_name)
            cached_data = self.cache.get(cache_key)
            
            if cached_data is not None:
                fetch_time_ms = int((time.time() - start_time) * 1000)
                logger.debug(f"Cache hit for {metadata_type} (org: {org_id}, object: {object_name})")
                
                return MetadataFetchResult(
                    metadata_type=metadata_type,
                    items=cached_data,
                    count=len(cached_data),
                    source="cache",
                    fetch_time_ms=fetch_time_ms
                )
            
            # Determine fetch method based on mode
            if mode == "mock":
                items = self._fetch_mock(metadata_type, object_name)
                source = "mock"
            else:
                # Determine API method from registry
                if self.registry.is_tooling_api_type(metadata_type):
                    try:
                        items = self._fetch_tooling_api(metadata_type, object_name)
                        source = "tooling_api"
                    except ValueError as e:
                        # Fallback to Metadata API if Tooling API says type is not available
                        if "not available in the Tooling API" in str(e):
                            logger.info(f"Falling back to Metadata API for {metadata_type} because it's not in Tooling API")
                            items = self._fetch_metadata_api(metadata_type, object_name)
                            source = "metadata_api"
                        else:
                            raise e
                else:
                    items = self._fetch_metadata_api(metadata_type, object_name)
                    source = "metadata_api"
            
            # Cache the results
            self.cache.set(cache_key, items, org_id, metadata_type, object_name)
            
            fetch_time_ms = int((time.time() - start_time) * 1000)
            
            logger.info(f"Fetched {len(items)} {metadata_type} items from {source} in {fetch_time_ms}ms")
            
            return MetadataFetchResult(
                metadata_type=metadata_type,
                items=items,
                count=len(items),
                source=source,
                fetch_time_ms=fetch_time_ms
            )
            
        except Exception as e:
            fetch_time_ms = int((time.time() - start_time) * 1000)
            logger.error(f"Failed to fetch {metadata_type}: {e}", exc_info=True)
            
            return MetadataFetchResult(
                metadata_type=metadata_type,
                items=[],
                count=0,
                source="error",
                fetch_time_ms=fetch_time_ms,
                error=str(e)
            )
    
    def _fetch_tooling_api(self, metadata_type: str, object_name: Optional[str]) -> List[Dict[str, Any]]:
        """Fetch using Tooling API (SOQL query).
        
        Args:
            metadata_type: Metadata type name
            object_name: Optional object scope
            
        Returns:
            List of metadata items
        """
        if not self.sf_client:
            raise ValueError("Salesforce client not available for live mode")
        
        start_time = time.time()
        
        # Construct generic SOQL query using FIELDS(ALL) for maximum field coverage
        query = f"SELECT FIELDS(ALL) FROM {metadata_type} LIMIT 200"
        
        # Add WHERE clause for object-scoped queries
        if object_name:
            if metadata_type == "ApexTrigger":
                # ApexTrigger uses TableEnumOrId for object reference
                query = f"SELECT FIELDS(ALL) FROM {metadata_type} WHERE TableEnumOrId = '{object_name}' LIMIT 200"
            elif metadata_type in ["ValidationRule", "WorkflowRule", "CustomField"]:
                # These types use EntityDefinition for object reference
                query = f"SELECT FIELDS(ALL) FROM {metadata_type} WHERE EntityDefinition.QualifiedApiName = '{object_name}' LIMIT 200"
            elif metadata_type == "Flow":
                # Flow doesn't directly support object scoping in Tooling API, keep generic query
                pass
            # For other types, keep generic query as object scoping may not be supported
        
        # Get API endpoint for logging
        api_endpoint = f"{self.sf_client.base_url}services/data/v{self.sf_client.api_version}/tooling/query/"
        
        logger.info(f"Tooling API endpoint: {api_endpoint}")
        logger.info(f"Executing Tooling API query: {query}")
        
        try:
            # Execute query with 5 second timeout using threading for cross-platform compatibility
            import threading
            import queue
            
            result_queue = queue.Queue()
            exception_queue = queue.Queue()
            
            def query_worker():
                try:
                    result = self.sf_client.query(query)
                    result_queue.put(result)
                except Exception as e:
                    exception_queue.put(e)
            
            # Start the query in a separate thread
            query_thread = threading.Thread(target=query_worker)
            query_thread.daemon = True
            query_thread.start()
            
            # Wait for result with timeout
            query_thread.join(timeout=5.0)
            
            if query_thread.is_alive():
                # Thread is still running, timeout occurred
                response_time = int((time.time() - start_time) * 1000)
                logger.error(f"Tooling API call timed out after {response_time}ms")
                raise ValueError("Request timed out after 5 seconds. The org may be slow or the query too complex. Try a more specific query.")
            
            # Check if there was an exception
            if not exception_queue.empty():
                raise exception_queue.get()
            
            # Get the result
            if not result_queue.empty():
                result = result_queue.get()
            else:
                raise ValueError("Query completed but no result was returned")
            
            response_time = int((time.time() - start_time) * 1000)
            logger.info(f"Tooling API response received in {response_time}ms")
            
            items = result.get('records', [])
            
            # Clean up the response (remove attributes, etc.)
            cleaned_items = []
            for item in items:
                cleaned_item = {k: v for k, v in item.items() if k != 'attributes'}
                cleaned_items.append(cleaned_item)
            
            logger.info(f"Successfully fetched {len(cleaned_items)} {metadata_type} items from Tooling API")
            return cleaned_items
            
        except TimeoutError:
            response_time = int((time.time() - start_time) * 1000)
            logger.error(f"Tooling API call timed out after {response_time}ms")
            raise ValueError("Request timed out after 5 seconds. The org may be slow or the query too complex. Try a more specific query.")
            
        except Exception as e:
            response_time = int((time.time() - start_time) * 1000)
            logger.error(f"Tooling API call failed after {response_time}ms: {e}")
            
            error_msg = str(e)
            if "INVALID_LOGIN" in error_msg or "Session expired" in error_msg:
                raise ValueError("Authentication failed. Please check your credentials and security token. Try clicking 'Test Connection'.")
            elif "REQUEST_LIMIT_EXCEEDED" in error_msg or "API_CURRENTLY_DISABLED" in error_msg:
                raise ValueError("API rate limit exceeded. Please wait a moment and try again.")
            elif "INVALID_TYPE" in error_msg or "sObject type" in error_msg:
                raise ValueError(f"Metadata type '{metadata_type}' is not available in the Tooling API for this org.")
            elif "timeout" in error_msg.lower():
                raise ValueError("Request timed out. The org may be slow or the query too complex. Try a more specific query.")
            else:
                raise ValueError(f"Tooling API query failed: {error_msg}")
    
    def _fetch_metadata_api(self, metadata_type: str, object_name: Optional[str]) -> List[Dict[str, Any]]:
        """Fetch using Metadata API (listMetadata).
        
        Args:
            metadata_type: Metadata type name
            object_name: Optional object scope (used as folder for folder-based types)
            
        Returns:
            List of metadata items
        """
        if not self.sf_client:
            raise ValueError("Salesforce client not available for live mode")
        
        if not hasattr(self.sf_client, 'mdapi'):
            raise ValueError("Salesforce client does not support Metadata API")
        
        start_time = time.time()
        
        try:
            # Create listMetadata query
            query = {
                'type': metadata_type
            }
            
            # Add folder for folder-based types
            if object_name:
                type_info = self.registry.get_type_info(metadata_type)
                if type_info and type_info.in_folder:
                    query['folder'] = object_name
            
            # Get API endpoint for logging
            api_endpoint = f"{self.sf_client.base_url}services/Soap/m/{self.sf_client.api_version}/"
            
            logger.info(f"Metadata API endpoint: {api_endpoint}")
            logger.info(f"Executing Metadata API listMetadata query: {query}")
            
            # Execute listMetadata call with 5 second timeout using threading for cross-platform compatibility
            import threading
            import queue
            
            result_queue = queue.Queue()
            exception_queue = queue.Queue()
            
            def metadata_worker():
                try:
                    result = self.sf_client.mdapi.list_metadata([query])
                    result_queue.put(result)
                except Exception as e:
                    exception_queue.put(e)
            
            # Start the query in a separate thread
            metadata_thread = threading.Thread(target=metadata_worker)
            metadata_thread.daemon = True
            metadata_thread.start()
            
            # Wait for result with timeout
            metadata_thread.join(timeout=5.0)
            
            if metadata_thread.is_alive():
                # Thread is still running, timeout occurred
                response_time = int((time.time() - start_time) * 1000)
                logger.error(f"Metadata API call timed out after {response_time}ms")
                raise ValueError("Request timed out after 5 seconds. The org may be slow or the query too complex. Try a more specific query.")
            
            # Check if there was an exception
            if not exception_queue.empty():
                raise exception_queue.get()
            
            # Get the result
            if not result_queue.empty():
                result = result_queue.get()
            else:
                raise ValueError("Query completed but no result was returned")
            
            response_time = int((time.time() - start_time) * 1000)
            logger.info(f"Metadata API response received in {response_time}ms")
            
            # Handle single result vs list
            if not isinstance(result, list):
                result = [result] if result else []
            
            # Convert to consistent format
            items = []
            for item in result:
                if item:
                    # Handle zeep objects and nested 'Values' from simple-salesforce
                    if hasattr(item, '__dict__'):
                        item_dict = dict(item.__dict__)
                    else:
                        item_dict = dict(item)
                    
                    # Aggressively flatten if 'Values' is present
                    if 'Values' in item_dict:
                        values_content = item_dict.pop('Values')
                        if isinstance(values_content, dict):
                            item_dict.update(dict(values_content))
                        elif hasattr(values_content, '__dict__'):
                            item_dict.update(dict(values_content.__dict__))
                    
                    items.append(item_dict)
            
            logger.info(f"Successfully fetched {len(items)} {metadata_type} items from Metadata API")
            return items
            
        except TimeoutError:
            response_time = int((time.time() - start_time) * 1000)
            logger.error(f"Metadata API call timed out after {response_time}ms")
            raise ValueError("Request timed out after 5 seconds. The org may be slow or the query too complex. Try a more specific query.")
            
        except Exception as e:
            response_time = int((time.time() - start_time) * 1000)
            logger.error(f"Metadata API call failed after {response_time}ms: {e}")
            
            error_msg = str(e)
            if "INVALID_LOGIN" in error_msg or "Session expired" in error_msg:
                raise ValueError("Authentication failed. Please check your credentials and security token. Try clicking 'Test Connection'.")
            elif "REQUEST_LIMIT_EXCEEDED" in error_msg or "API_CURRENTLY_DISABLED" in error_msg:
                raise ValueError("API rate limit exceeded. Please wait a moment and try again.")
            elif "INVALID_TYPE" in error_msg or "Unknown type" in error_msg:
                raise ValueError(f"Metadata type '{metadata_type}' is not available in the Metadata API for this org.")
            elif "timeout" in error_msg.lower():
                raise ValueError("Request timed out. The org may be slow or the query too complex. Try a more specific query.")
            else:
                raise ValueError(f"Metadata API call failed: {error_msg}")
    
    def _fetch_mock(self, metadata_type: str, object_name: Optional[str]) -> List[Dict[str, Any]]:
        """Return mock data for testing.
        
        Args:
            metadata_type: Metadata type name
            object_name: Optional object scope
            
        Returns:
            List of mock metadata items (at least 3 items)
        """
        import os
        
        start_time = time.time()
        
        try:
            # Enhanced fixture loading with better path resolution
            mock_data = self._load_mock_fixtures(metadata_type)
            
            # Get mock items for the metadata type
            items = mock_data.get(metadata_type, [])
            
            # Enhanced object filtering
            if object_name and items:
                items = self._filter_mock_items_by_object(items, object_name, metadata_type)
            
            # Ensure we return at least 3 items for any type (requirement 7.2)
            if len(items) < 3:
                # Generate additional mock items to meet the requirement
                additional_items = self._generate_generic_mock_items(metadata_type, object_name, 3 - len(items))
                items.extend(additional_items)
                logger.debug(f"Generated {len(additional_items)} additional mock items")
            
            # Return at least 3 items but limit to reasonable number for performance
            result_items = items[:max(3, min(len(items), 10))]
            
            # Ensure response time is under 100ms (requirement 7.5)
            elapsed_time = (time.time() - start_time) * 1000
            if elapsed_time > 100:
                logger.warning(f"Mock fetch took {elapsed_time:.1f}ms, exceeding 100ms requirement")
            else:
                logger.debug(f"Mock fetch completed in {elapsed_time:.1f}ms")
            
            logger.info(f"Successfully returned {len(result_items)} mock {metadata_type} items")
            return result_items
            
        except Exception as e:
            elapsed_time = (time.time() - start_time) * 1000
            logger.error(f"Failed to load mock data for {metadata_type} after {elapsed_time:.1f}ms: {e}")
            # Always return at least 3 items even on error (requirement 7.2)
            return self._generate_generic_mock_items(metadata_type, object_name, 3)
    
    def _load_mock_fixtures(self, metadata_type: str) -> Dict[str, List[Dict[str, Any]]]:
        """Load mock data fixtures with enhanced path resolution and caching.
        
        Args:
            metadata_type: Metadata type name to determine which fixture file to load
            
        Returns:
            Dictionary containing mock data for metadata types
        """
        import os
        
        # Use caching to avoid repeated file I/O within the same session
        cache_key = f"mock_fixtures_{metadata_type}"
        if hasattr(self, '_fixture_cache') and cache_key in self._fixture_cache:
            logger.debug(f"Using cached mock fixtures for {metadata_type}")
            return self._fixture_cache[cache_key]
        
        if not hasattr(self, '_fixture_cache'):
            self._fixture_cache = {}
        
        try:
            # Enhanced path resolution - try multiple possible locations
            possible_paths = self._get_fixture_file_paths(metadata_type)
            
            mock_data = {}
            for mock_file in possible_paths:
                if os.path.exists(mock_file):
                    try:
                        with open(mock_file, 'r', encoding='utf-8') as f:
                            mock_data = json.load(f)
                        logger.debug(f"Successfully loaded mock data from {mock_file}")
                        break
                    except (json.JSONDecodeError, IOError) as e:
                        logger.warning(f"Failed to load mock data from {mock_file}: {e}")
                        continue
                else:
                    logger.debug(f"Mock data file not found: {mock_file}")
            
            # Cache the loaded data
            self._fixture_cache[cache_key] = mock_data
            
            if not mock_data:
                logger.warning(f"No mock data fixtures found for {metadata_type}")
            
            return mock_data
            
        except Exception as e:
            logger.error(f"Error loading mock fixtures for {metadata_type}: {e}")
            return {}
    
    def _get_fixture_file_paths(self, metadata_type: str) -> List[str]:
        """Get possible paths for fixture files based on metadata type.
        
        Args:
            metadata_type: Metadata type name
            
        Returns:
            List of possible file paths to try
        """
        import os
        
        # Determine which fixture file to use based on API type
        if self.registry.is_tooling_api_type(metadata_type):
            fixture_filename = "mock_tooling_api_responses.json"
        else:
            fixture_filename = "mock_metadata_api_responses.json"
        
        # Try multiple possible locations for the fixture files
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        possible_paths = [
            # Relative to current file (metadata module)
            os.path.join(current_dir, "..", "..", "tests", "fixtures", "metadata", fixture_filename),
            
            # Relative to project root (MultiAgent directory)
            os.path.join(current_dir, "..", "..", "..", "tests", "fixtures", "metadata", fixture_filename),
            
            # Direct path from MultiAgent root
            os.path.join(os.getcwd(), "tests", "fixtures", "metadata", fixture_filename),
            os.path.join(os.getcwd(), "MultiAgent", "tests", "fixtures", "metadata", fixture_filename),
            
            # Absolute path construction
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(current_dir))), 
                        "MultiAgent", "tests", "fixtures", "metadata", fixture_filename),
        ]
        
        # Normalize all paths
        normalized_paths = [os.path.normpath(path) for path in possible_paths]
        
        # Remove duplicates while preserving order
        unique_paths = []
        for path in normalized_paths:
            if path not in unique_paths:
                unique_paths.append(path)
        
        return unique_paths
    
    def _filter_mock_items_by_object(self, items: List[Dict[str, Any]], object_name: str, metadata_type: str) -> List[Dict[str, Any]]:
        """Filter mock items by object name with enhanced matching logic.
        
        Args:
            items: List of mock items to filter
            object_name: Object name to filter by
            metadata_type: Metadata type for context-specific filtering
            
        Returns:
            Filtered list of items
        """
        filtered_items = []
        
        for item in items:
            item_matches = False
            
            # Type-specific filtering logic
            if metadata_type == "ApexTrigger":
                # ApexTrigger uses TableEnumOrId for object reference
                if item.get('TableEnumOrId') == object_name:
                    item_matches = True
            
            elif metadata_type in ["ValidationRule", "WorkflowRule"]:
                # These types use fullName with object prefix
                if 'fullName' in item and item['fullName'].startswith(f"{object_name}."):
                    item_matches = True
            
            elif metadata_type in ["CustomField", "BusinessProcess", "RecordType"]:
                # EntityDefinition-based types
                if item.get('EntityDefinition', {}).get('QualifiedApiName') == object_name:
                    item_matches = True
            
            elif metadata_type == "Flow":
                # Flow filtering by description or name containing object reference
                flow_text = f"{item.get('MasterLabel', '')} {item.get('Description', '')} {item.get('ApiName', '')}"
                if object_name.lower() in flow_text.lower():
                    item_matches = True
            
            elif metadata_type in ["EmailTemplate", "CustomLabel"]:
                # Check if object name appears in template/label content
                content_text = f"{item.get('name', '')} {item.get('description', '')} {item.get('shortDescription', '')} {item.get('value', '')}"
                if object_name.lower() in content_text.lower():
                    item_matches = True
            
            else:
                # Generic fallback - check common fields for object name
                searchable_fields = ['fullName', 'Name', 'MasterLabel', 'description', 'ApiName', 'DeveloperName']
                for field in searchable_fields:
                    if field in item and object_name.lower() in str(item[field]).lower():
                        item_matches = True
                        break
            
            if item_matches:
                filtered_items.append(item)
        
        if filtered_items:
            logger.debug(f"Filtered {len(filtered_items)} items for object '{object_name}' from {len(items)} total items")
        else:
            logger.debug(f"No object-specific items found for '{object_name}', returning all {len(items)} items")
            # Return all items if no specific matches found
            filtered_items = items
        
        return filtered_items
    
    def _generate_generic_mock_items(self, metadata_type: str, object_name: Optional[str], count: int = 3) -> List[Dict[str, Any]]:
        """Generate generic mock items when fixtures are not available.
        
        Args:
            metadata_type: Metadata type name
            object_name: Optional object scope
            count: Number of items to generate
            
        Returns:
            List of generic mock items
        """
        items = []
        
        for i in range(count):
            # Base item with common fields
            item = {
                "Id": f"mock{i:03d}000000000{i}AAA",
                "CreatedDate": "2024-01-15T10:30:00.000+0000",
                "LastModifiedDate": "2024-01-20T14:45:00.000+0000"
            }
            
            # Add type-specific fields based on metadata type
            if metadata_type == "ApexClass":
                item.update({
                    "Name": f"Mock{metadata_type}{i+1}",
                    "ApiVersion": 58.0,
                    "Status": "Active",
                    "IsValid": True,
                    "LengthWithoutComments": 150 + i * 50,
                    "Body": f"public class Mock{metadata_type}{i+1} {{\n    // Mock implementation\n}}",
                    "CreatedById": "005000000000001AAA",
                    "LastModifiedById": "005000000000001AAA",
                    "SystemModstamp": "2024-01-20T14:45:00.000+0000"
                })
            
            elif metadata_type == "ApexTrigger":
                target_object = object_name or "Account"
                item.update({
                    "Name": f"Mock{target_object}Trigger{i+1}",
                    "TableEnumOrId": target_object,
                    "UsageBeforeInsert": i % 2 == 0,
                    "UsageAfterInsert": True,
                    "UsageBeforeUpdate": i % 3 == 0,
                    "UsageAfterUpdate": i % 2 == 1,
                    "UsageBeforeDelete": False,
                    "UsageAfterDelete": False,
                    "UsageAfterUndelete": False,
                    "ApiVersion": 58.0,
                    "Status": "Active",
                    "IsValid": True,
                    "LengthWithoutComments": 100 + i * 30,
                    "Body": f"trigger Mock{target_object}Trigger{i+1} on {target_object} (before insert, after insert) {{\n    // Mock trigger logic\n}}",
                    "CreatedById": "005000000000001AAA",
                    "LastModifiedById": "005000000000001AAA",
                    "SystemModstamp": "2024-01-20T14:45:00.000+0000"
                })
            
            elif metadata_type == "Flow":
                item.update({
                    "MasterLabel": f"Mock Flow {i+1}",
                    "ApiName": f"Mock_Flow_{i+1}",
                    "ProcessType": ["AutoLaunchedFlow", "Flow", "Workflow"][i % 3],
                    "TriggerType": ["RecordBeforeSave", "RecordAfterSave", "PlatformEvent"][i % 3],
                    "Status": "Active",
                    "IsActive": True,
                    "ApiVersion": 58.0,
                    "Description": f"Mock flow for testing purposes {i+1}",
                    "CreatedById": "005000000000001AAA",
                    "LastModifiedById": "005000000000001AAA",
                    "SystemModstamp": "2024-01-20T14:45:00.000+0000"
                })
            
            elif metadata_type == "LightningComponentBundle":
                item.update({
                    "MasterLabel": f"Mock Component {i+1}",
                    "ApiName": f"mockComponent{i+1}",
                    "Description": f"Mock Lightning Web Component {i+1}",
                    "IsExposed": i % 2 == 0,
                    "ApiVersion": 58.0,
                    "CreatedById": "005000000000001AAA",
                    "LastModifiedById": "005000000000001AAA",
                    "SystemModstamp": "2024-01-20T14:45:00.000+0000"
                })
            
            elif metadata_type == "ValidationRule":
                target_object = object_name or "Account"
                item.update({
                    "fullName": f"{target_object}.Mock_Validation_Rule_{i+1}",
                    "active": True,
                    "description": f"Mock validation rule {i+1} for {target_object}",
                    "errorConditionFormula": f"ISBLANK(Name)",
                    "errorMessage": f"Mock validation error message {i+1}",
                    "errorDisplayField": "Name",
                    "createdByName": "System Administrator",
                    "lastModifiedByName": "System Administrator"
                })
            
            elif metadata_type == "WorkflowRule":
                target_object = object_name or "Account"
                item.update({
                    "fullName": f"{target_object}.Mock_Workflow_Rule_{i+1}",
                    "active": True,
                    "description": f"Mock workflow rule {i+1} for {target_object}",
                    "triggerType": ["onCreateOnly", "onAllChanges", "onCreateOrTriggeringUpdate"][i % 3],
                    "criteriaItems": [
                        {
                            "field": f"{target_object}.Name",
                            "operation": "notEqual",
                            "value": None
                        }
                    ],
                    "createdByName": "System Administrator",
                    "lastModifiedByName": "System Administrator"
                })
            
            elif metadata_type == "CustomLabel":
                item.update({
                    "fullName": f"Mock_Label_{i+1}",
                    "language": "en_US",
                    "protected": False,
                    "shortDescription": f"Mock custom label {i+1}",
                    "value": f"Mock label value {i+1}",
                    "categories": f"Mock,Label{i+1}",
                    "createdByName": "System Administrator",
                    "lastModifiedByName": "System Administrator"
                })
            
            elif metadata_type == "EmailTemplate":
                item.update({
                    "fullName": f"Mock_Email_Template_{i+1}",
                    "name": f"Mock Email Template {i+1}",
                    "description": f"Mock email template {i+1} for testing",
                    "subject": f"Mock Email Subject {i+1}",
                    "type": ["text", "html", "custom"][i % 3],
                    "uiType": "Aloha",
                    "available": True,
                    "encodingKey": "UTF-8",
                    "createdByName": "System Administrator",
                    "lastModifiedByName": "System Administrator"
                })
            
            elif metadata_type == "PlatformEventChannel":
                item.update({
                    "fullName": f"Mock_Event_{i+1}__e",
                    "label": f"Mock Event {i+1}",
                    "description": f"Mock platform event {i+1} for testing",
                    "eventType": ["StandardVolume", "HighVolume"][i % 2],
                    "channelType": "event",
                    "createdByName": "System Administrator",
                    "lastModifiedByName": "System Administrator"
                })
            
            else:
                # Generic fallback for unknown metadata types
                item.update({
                    "Name": f"Mock{metadata_type}{i+1}",
                    "fullName": f"Mock_{metadata_type}_{i+1}",
                    "description": f"Mock {metadata_type} {i+1} for testing",
                    "active": True,
                    "createdByName": "System Administrator",
                    "lastModifiedByName": "System Administrator"
                })
            
            items.append(item)
        
        logger.debug(f"Generated {len(items)} generic mock items for {metadata_type}")
        return items