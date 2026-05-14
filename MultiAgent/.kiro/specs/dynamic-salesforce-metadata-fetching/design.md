# Design Document: Dynamic Salesforce Metadata Fetching

## Overview

This feature extends the existing Salesforce integration to enable dynamic fetching of ANY Salesforce metadata type through natural language queries. The system will use LLM-based extraction to understand user intent, Salesforce's `describeMetadata()` API to discover available metadata types dynamically, and adaptive formatting to display any metadata type without hardcoded handlers.

### Key Design Principles

1. **Zero Hardcoding**: No hardcoded metadata type lists or type-specific handlers
2. **Dynamic Discovery**: Use Salesforce APIs to discover available metadata types at runtime
3. **LLM-Powered**: Leverage LLM for natural language understanding and metadata type extraction
4. **Adaptive Formatting**: Generic formatters that work for any metadata structure
5. **Backward Compatible**: Existing object queries continue to work unchanged

### Research Summary

Based on research into Salesforce APIs and the simple-salesforce Python library:

- **describeMetadata()**: Returns all available metadata types in an org (100+ types typically). Available via `mdapi.describe()` in simple-salesforce.
- **listMetadata()**: Lists metadata components of a specific type. Available via `mdapi.list_metadata(query)`.
- **Tooling API**: Best for code-related metadata (ApexClass, ApexTrigger, Flow, LightningComponentBundle). Supports SOQL queries like `SELECT * FROM ApexClass`.
- **Metadata API**: Best for configuration metadata (ValidationRule, WorkflowRule, CustomLabel). Uses listMetadata() calls.
- **API Selection**: Tooling API is preferred for development tools and provides richer query capabilities. Metadata API is used for deployment and configuration management.

## Architecture

### Component Diagram

```mermaid
graph TB
    User[User Query] --> Router[Query Router]
    Router --> LLMExtractor[LLM Metadata Type Extractor]
    LLMExtractor --> FuzzyMatcher[Fuzzy Type Matcher]
    FuzzyMatcher --> Registry[Metadata Type Registry]
    Registry --> MetadataFetcher[Generic Metadata Fetcher]
    MetadataFetcher --> Cache[Session Metadata Cache]
    MetadataFetcher --> ToolingAPI[Tooling API Client]
    MetadataFetcher --> MetadataAPI[Metadata API Client]
    ToolingAPI --> Formatter[Adaptive Formatter]
    MetadataAPI --> Formatter
    Cache --> Formatter
    Formatter --> Response[Formatted Response]
```

### Data Flow

1. **Query Reception**: User submits natural language query (e.g., "show me all flows")
2. **Type Extraction**: LLM extracts metadata type and optional object scope
3. **Type Matching**: Fuzzy matcher maps extracted type to official Salesforce type name
4. **Registry Lookup**: Verify type exists in org and determine API method
5. **Cache Check**: Check if metadata is already cached in session
6. **API Call**: If not cached, fetch from appropriate API (Tooling or Metadata)
7. **Adaptive Formatting**: Format response based on returned fields
8. **Response**: Return formatted markdown to user

## Components and Interfaces

### 1. Metadata Type Registry

**Purpose**: Dynamically store and manage available metadata types discovered from the org.

**Interface**:
```python
class MetadataTypeRegistry:
    def __init__(self, sf_client: Salesforce):
        self.sf_client = sf_client
        self.types: Dict[str, MetadataTypeInfo] = {}
        self.last_refresh: Optional[datetime] = None
    
    def refresh(self) -> None:
        """Call describeMetadata() and populate registry"""
        
    def get_type_info(self, type_name: str) -> Optional[MetadataTypeInfo]:
        """Get metadata type information"""
        
    def get_all_types(self) -> List[str]:
        """Get list of all available type names"""
        
    def is_tooling_api_type(self, type_name: str) -> bool:
        """Check if type uses Tooling API"""

@dataclass
class MetadataTypeInfo:
    name: str  # Official Salesforce type name
    xml_name: str  # XML name for Metadata API
    directory_name: str  # Directory name in package
    suffix: str  # File suffix
    in_folder: bool  # Whether type is stored in folders
    api_method: str  # "tooling" or "metadata"
```

**Implementation Notes**:
- Stored in Streamlit session state: `st.session_state.metadata_registry`
- Refreshed on org connection and "Test Connection" button click
- Uses `sf.mdapi.describe()` to get metadata type list
- Determines API method based on type name (ApexClass, Flow, etc. use Tooling API)

### 2. LLM Metadata Type Extractor

**Purpose**: Extract metadata type and object scope from natural language queries.

**Interface**:
```python
class LLMMetadataExtractor:
    def __init__(self, llm_client: LLMClient, registry: MetadataTypeRegistry):
        self.llm_client = llm_client
        self.registry = registry
    
    def extract(self, query: str) -> MetadataExtractionResult:
        """Extract metadata type from natural language query"""

@dataclass
class MetadataExtractionResult:
    metadata_type: Optional[str]  # Extracted type name
    object_name: Optional[str]  # Optional object scope
    confidence: float  # Confidence score 0.0-1.0
    raw_extraction: str  # Raw LLM output
```

**LLM Prompt Template**:
```
You are a Salesforce metadata expert. Extract the metadata type from the user query.

Available metadata types in this org:
{type_list}

User query: "{query}"

Extract:
1. The Salesforce metadata type name (e.g., "Flow", "ApexClass", "ValidationRule")
2. Optional object name if query is object-specific (e.g., "Account", "Contact")
3. Confidence score (0.0-1.0)

Return JSON:
{
  "metadata_type": "Flow",
  "object_name": null,
  "confidence": 0.95
}
```

**Implementation Notes**:
- Uses `llm_client.generate_json_with_fallback()` for structured extraction
- Confidence threshold: 0.3 (below this, route to general_qa)
- Validates extracted type against registry
- Logs extraction at DEBUG level with confidence score

### 3. Fuzzy Metadata Type Matcher

**Purpose**: Map user input variations to official Salesforce metadata type names.

**Interface**:
```python
class FuzzyMetadataMatcher:
    def __init__(self, registry: MetadataTypeRegistry):
        self.registry = registry
        self.common_aliases = self._load_aliases()
    
    def match(self, user_input: str) -> Optional[str]:
        """Match user input to official metadata type name"""
        
    def _load_aliases(self) -> Dict[str, str]:
        """Load common aliases (lwc -> LightningComponentBundle)"""
        
    def _fuzzy_match(self, input: str, threshold: float = 0.7) -> Optional[str]:
        """Perform fuzzy string matching"""
```

**Common Aliases**:
```python
COMMON_ALIASES = {
    "flows": "Flow",
    "flow definitions": "Flow",
    "apex classes": "ApexClass",
    "apex": "ApexClass",
    "triggers": "ApexTrigger",
    "lwc": "LightningComponentBundle",
    "lightning web components": "LightningComponentBundle",
    "validation rules": "ValidationRule",
    "platform events": "PlatformEventChannel",
    "email templates": "EmailTemplate",
    "custom labels": "CustomLabel",
}
```

**Implementation Notes**:
- First check exact match (case-insensitive)
- Then check common aliases
- Finally use fuzzy string matching (Levenshtein distance) with 0.7 threshold
- Return None if no match above threshold
- Log alternatives at DEBUG level when multiple matches found

### 4. Generic Metadata Fetcher

**Purpose**: Fetch metadata from Salesforce using appropriate API without type-specific logic.

**Interface**:
```python
class GenericMetadataFetcher:
    def __init__(self, sf_client: Salesforce, registry: MetadataTypeRegistry, cache: MetadataCache):
        self.sf_client = sf_client
        self.registry = registry
        self.cache = cache
    
    def fetch(self, metadata_type: str, object_name: Optional[str] = None, mode: str = "live") -> MetadataFetchResult:
        """Fetch metadata of specified type"""
        
    def _fetch_tooling_api(self, metadata_type: str, object_name: Optional[str]) -> List[Dict]:
        """Fetch using Tooling API (SOQL query)"""
        
    def _fetch_metadata_api(self, metadata_type: str, object_name: Optional[str]) -> List[Dict]:
        """Fetch using Metadata API (listMetadata)"""
        
    def _fetch_mock(self, metadata_type: str, object_name: Optional[str]) -> List[Dict]:
        """Return mock data for testing"""

@dataclass
class MetadataFetchResult:
    metadata_type: str
    items: List[Dict[str, Any]]
    count: int
    source: str  # "cache", "tooling_api", "metadata_api", "mock"
    fetch_time_ms: int
    error: Optional[str] = None
```

**Tooling API Query Pattern**:
```python
# Generic SOQL query for Tooling API types
query = f"SELECT FIELDS(ALL) FROM {metadata_type} LIMIT 200"

# With object scope (for types that support it)
if object_name:
    query = f"SELECT FIELDS(ALL) FROM {metadata_type} WHERE EntityDefinition.QualifiedApiName = '{object_name}' LIMIT 200"
```

**Metadata API Query Pattern**:
```python
# Generic listMetadata call
query = mdapi.ListMetadataQuery(type=metadata_type)
if object_name:
    query.folder = object_name  # For folder-based types
result = mdapi.list_metadata(query)
```

**Implementation Notes**:
- Check cache first (cache key: `{org_id}:{metadata_type}:{object_name}`)
- Determine API method from registry
- Handle authentication errors with clear messages
- Handle rate limits with appropriate error messages
- Timeout: 5 seconds for API calls
- Log API endpoint, query, and response time at INFO level

### 5. Adaptive Metadata Formatter

**Purpose**: Format any metadata type for display without type-specific formatters.

**Interface**:
```python
class AdaptiveMetadataFormatter:
    def format(self, result: MetadataFetchResult) -> str:
        """Format metadata fetch result as markdown"""
        
    def _format_header(self, metadata_type: str, count: int, source: str) -> str:
        """Format response header"""
        
    def _format_item(self, item: Dict[str, Any]) -> str:
        """Format single metadata item"""
        
    def _format_field_name(self, field_name: str) -> str:
        """Convert camelCase to Title Case"""
        
    def _format_field_value(self, field_name: str, value: Any) -> str:
        """Format field value based on type"""
```

**Formatting Rules**:
1. **Header**: `## {MetadataType} ({count} items) [Source: {source}]`
2. **Field Names**: Convert camelCase to Title Case (e.g., "ApiVersion" → "API Version")
3. **Boolean Values**: Display as "Yes/No" or "Active/Inactive" based on field name
4. **Timestamps**: Format as ISO 8601 (YYYY-MM-DD HH:MM:SS)
5. **Null Values**: Skip null fields
6. **Pagination**: Show first 20 items, indicate total count

**Example Output**:
```markdown
## Flows (15 items) [Source: tooling_api]

### Flow: Account_Validation_Flow
- **API Version**: 58.0
- **Status**: Active
- **Process Type**: AutoLaunched Flow
- **Last Modified**: 2024-01-15 10:30:00
- **Description**: Validates account data on creation

### Flow: Opportunity_Approval
- **API Version**: 58.0
- **Status**: Active
- **Process Type**: Record-Triggered Flow
- **Last Modified**: 2024-01-10 14:20:00

(Showing 2 of 15 flows)
```

### 6. Metadata Cache

**Purpose**: Cache fetched metadata in session to avoid redundant API calls.

**Interface**:
```python
class MetadataCache:
    def __init__(self):
        self.cache: Dict[str, CacheEntry] = {}
    
    def get(self, key: str) -> Optional[List[Dict]]:
        """Get cached metadata"""
        
    def set(self, key: str, data: List[Dict]) -> None:
        """Cache metadata"""
        
    def clear(self) -> None:
        """Clear all cached metadata"""
        
    def clear_org(self, org_id: str) -> None:
        """Clear cache for specific org"""

@dataclass
class CacheEntry:
    data: List[Dict[str, Any]]
    timestamp: datetime
    org_id: str
    metadata_type: str
```

**Cache Key Format**: `{org_id}:{metadata_type}:{object_name or 'all'}`

**Implementation Notes**:
- Stored in Streamlit session state: `st.session_state.metadata_cache`
- No TTL (cache valid for session duration)
- Cleared on "Test Connection" button click
- Cleared on mode switch (mock ↔ live)
- Cache hit logged at DEBUG level with cache age

### 7. Router Integration

**Purpose**: Integrate metadata fetching into existing query routing system.

**Modifications to Existing Router**:
```python
class QueryRouter:
    def route(self, query: str, context: Dict) -> RouteResult:
        # Existing routing logic...
        
        # NEW: Check for metadata type queries
        extraction = self.metadata_extractor.extract(query)
        if extraction.confidence >= 0.3:
            return RouteResult(
                handler="salesforce_metadata",
                params={
                    "metadata_type": extraction.metadata_type,
                    "object_name": extraction.object_name
                }
            )
        
        # Existing handlers...
```

**Handler Signature**:
```python
def handle_salesforce_metadata(
    query: str,
    metadata_type: Optional[str] = None,
    object_name: Optional[str] = None,
    mode: str = "live",
    **kwargs
) -> str:
    """Handle Salesforce metadata queries"""
```

## Data Models

### Metadata Type Information
```python
@dataclass
class MetadataTypeInfo:
    name: str  # "ApexClass"
    xml_name: str  # "ApexClass"
    directory_name: str  # "classes"
    suffix: str  # "cls"
    in_folder: bool  # False
    api_method: str  # "tooling" or "metadata"
    child_xml_names: List[str]  # For types with children
```

### Metadata Extraction Result
```python
@dataclass
class MetadataExtractionResult:
    metadata_type: Optional[str]
    object_name: Optional[str]
    confidence: float
    raw_extraction: str
```

### Metadata Fetch Result
```python
@dataclass
class MetadataFetchResult:
    metadata_type: str
    items: List[Dict[str, Any]]
    count: int
    source: str  # "cache", "tooling_api", "metadata_api", "mock"
    fetch_time_ms: int
    error: Optional[str] = None
```

### Cache Entry
```python
@dataclass
class CacheEntry:
    data: List[Dict[str, Any]]
    timestamp: datetime
    org_id: str
    metadata_type: str
    object_name: Optional[str]
```

## Error Handling

### Error Categories and Responses

1. **Metadata Type Not Found**
   - Error: User requests type not in registry
   - Response: "Metadata type '{type}' not found. Did you mean: {suggestions}?"
   - Action: Use fuzzy matching to suggest similar types

2. **Authentication Failure**
   - Error: API authentication fails
   - Response: "Authentication failed. Please check your credentials and security token. Try clicking 'Test Connection'."
   - Action: Log full error, suggest reconnection

3. **API Rate Limit**
   - Error: Salesforce API rate limit exceeded
   - Response: "API rate limit exceeded. Please wait a moment and try again."
   - Action: Log rate limit status

4. **No Results Found**
   - Error: Query returns zero results
   - Response: "No {metadata_type} found{' for ' + object_name if object_name else ''}. Try a different query."
   - Action: Suggest alternative queries

5. **Object Not Found**
   - Error: Object-scoped query targets non-existent object
   - Response: "Object '{object_name}' not found. Available objects: {suggestions}"
   - Action: List available objects

6. **API Timeout**
   - Error: API call exceeds 5 second timeout
   - Response: "Request timed out. The org may be slow or the query too complex. Try a more specific query."
   - Action: Log timeout details

7. **LLM Extraction Failure**
   - Error: LLM fails to extract metadata type
   - Response: Route to general_qa handler
   - Action: Log query for review at WARNING level

### Error Logging

All errors logged with:
- Timestamp
- Error type
- Full stack trace
- User query
- Org context (mode, org_type, username)

## Testing Strategy

### Property-Based Testing Assessment

Property-based testing is **NOT applicable** to this feature for the following reasons:

1. **External API Dependencies**: The core functionality relies on external Salesforce APIs (Tooling API, Metadata API, describeMetadata), which are not pure functions and cannot be meaningfully tested with property-based approaches
2. **LLM Non-Determinism**: The LLM-based metadata type extraction is inherently non-deterministic and produces varying outputs for the same input
3. **Side Effects**: The feature involves significant side effects including API calls, session state management, and caching operations
4. **Configuration and Integration**: Most of the logic is API integration, configuration management, and data transformation from external sources rather than algorithmic transformations with universal properties

**Testing Approach**: This feature will use unit tests with mocks, integration tests with real Salesforce sandbox orgs, snapshot tests for formatter output consistency, and example-based tests for specific metadata types and edge cases.

### Unit Tests

**Test Coverage**:
1. **Metadata Type Registry**
   - Test refresh from mock describeMetadata response
   - Test type lookup (exists and not exists)
   - Test API method determination

2. **LLM Extractor**
   - Test extraction with clear queries ("show me all flows")
   - Test extraction with ambiguous queries
   - Test confidence scoring
   - Test object-scoped extraction ("validation rules for Account")

3. **Fuzzy Matcher**
   - Test exact matches
   - Test common aliases
   - Test fuzzy matching with various thresholds
   - Test plural handling

4. **Generic Fetcher**
   - Test Tooling API query construction
   - Test Metadata API query construction
   - Test object-scoped filtering
   - Test mock mode responses
   - Test error handling (auth, rate limit, timeout)

5. **Adaptive Formatter**
   - Test header formatting
   - Test field name conversion (camelCase → Title Case)
   - Test boolean formatting
   - Test timestamp formatting
   - Test pagination (>20 items)

6. **Cache**
   - Test cache hit/miss
   - Test cache key generation
   - Test cache clearing (all, by org)

7. **Router Integration**
   - Test metadata query detection
   - Test routing to metadata handler
   - Test backward compatibility (object queries still work)

### Integration Tests

1. **End-to-End Mock Mode**
   - Test complete flow from query to formatted response
   - Test various metadata types
   - Test object-scoped queries
   - Test cache behavior

2. **Live Mode** (requires Salesforce org)
   - Test actual API calls to Salesforce
   - Test authentication
   - Test rate limiting behavior
   - Test large result sets

### Property-Based Testing

**Assessment**: Property-based testing is **NOT appropriate** for this feature because:

1. **External API Dependency**: The feature relies heavily on external Salesforce APIs (Tooling API, Metadata API), which are not pure functions
2. **LLM Non-Determinism**: LLM extraction results are non-deterministic and vary with input
3. **Configuration-Heavy**: Much of the logic is configuration and API integration, not algorithmic transformations
4. **Side Effects**: API calls, caching, and session state management are side-effect operations

**Alternative Testing Approach**:
- **Unit tests** with mocks for API clients and LLM responses
- **Integration tests** with real Salesforce sandbox org
- **Snapshot tests** for formatter output consistency
- **Example-based tests** for specific metadata types and edge cases

### Test Organization

```
tests/
├── unit/
│   ├── test_metadata_registry.py
│   ├── test_llm_extractor.py
│   ├── test_fuzzy_matcher.py
│   ├── test_generic_fetcher.py
│   ├── test_adaptive_formatter.py
│   ├── test_cache.py
│   └── test_router_integration.py
├── integration/
│   ├── test_end_to_end_mock.py
│   └── test_end_to_end_live.py
└── fixtures/
    ├── mock_describe_metadata.json
    ├── mock_tooling_api_responses.json
    └── mock_metadata_api_responses.json
```

## Implementation Plan

### Phase 1: Core Infrastructure
1. Implement MetadataTypeRegistry with describeMetadata integration
2. Implement MetadataCache with session state storage
3. Create mock data fixtures for testing

### Phase 2: Extraction and Matching
1. Implement LLMMetadataExtractor with prompt engineering
2. Implement FuzzyMetadataMatcher with common aliases
3. Unit test extraction and matching logic

### Phase 3: Fetching and Formatting
1. Implement GenericMetadataFetcher for Tooling API
2. Implement GenericMetadataFetcher for Metadata API
3. Implement AdaptiveMetadataFormatter
4. Unit test fetching and formatting

### Phase 4: Integration
1. Integrate with existing Router
2. Update SalesforceMetadataHandler
3. Add session state management
4. Integration testing

### Phase 5: Polish and Documentation
1. Error handling and user feedback
2. Logging and debugging support
3. Performance optimization
4. Documentation and examples

## Performance Considerations

### Optimization Strategies

1. **Caching**
   - Cache describeMetadata results for session duration
   - Cache fetched metadata by type and object
   - Cache LLM extraction results for identical queries

2. **Lazy Loading**
   - Only call describeMetadata on first metadata query
   - Don't fetch all types upfront

3. **Pagination**
   - Limit API queries to 200 results
   - Display first 20 items, indicate total count

4. **Timeouts**
   - 5 second timeout for API calls
   - 200ms timeout for LLM extraction

### Performance Targets

- **Mock Mode**: < 100ms response time
- **Live Mode (cached)**: < 50ms response time
- **Live Mode (API call)**: < 5 seconds response time
- **LLM Extraction**: < 200ms

## Security Considerations

1. **Credential Handling**
   - Never log passwords or security tokens
   - Use existing credential management system
   - Clear credentials on logout

2. **API Access**
   - Respect Salesforce API rate limits
   - Use read-only operations (no create/update/delete)
   - Validate all user inputs before API calls

3. **Error Messages**
   - Don't expose internal system details in error messages
   - Log full errors server-side only
   - Sanitize user inputs in logs

## Backward Compatibility

### Ensuring Existing Functionality Works

1. **Object Queries**
   - "list objects" → existing object fetching logic
   - "describe Account" → existing object describe logic
   - No changes to existing handler signatures

2. **Router Behavior**
   - Metadata queries detected by LLM confidence threshold
   - Low confidence queries route to existing handlers
   - Existing intent patterns unchanged

3. **Session State**
   - New cache and registry stored in separate session keys
   - No conflicts with existing session data

### Migration Strategy

1. Deploy with feature flag (disabled by default)
2. Test with subset of users
3. Monitor error rates and performance
4. Gradually enable for all users
5. Deprecate hardcoded metadata type lists (if any)

## Future Enhancements

1. **Metadata Relationships**
   - Show relationships between metadata types
   - "Show all flows that use this Apex class"

2. **Metadata Search**
   - Full-text search across metadata
   - "Find all components containing 'validation'"

3. **Metadata Comparison**
   - Compare metadata between orgs
   - "Show differences in flows between sandbox and production"

4. **Metadata Visualization**
   - Dependency graphs
   - Architecture diagrams

5. **Metadata Export**
   - Export metadata to JSON/CSV
   - Bulk download capabilities

6. **Metadata Insights**
   - Usage analytics
   - Complexity metrics
   - Best practice recommendations
