# Implementation Plan: Dynamic Salesforce Metadata Fetching

## Overview

This implementation plan breaks down the dynamic Salesforce metadata fetching feature into discrete coding tasks. The feature enables users to query ANY Salesforce metadata type through natural language, using LLM-based extraction, dynamic type discovery via describeMetadata() API, and adaptive formatting. The implementation follows a bottom-up approach: core infrastructure first, then extraction/matching logic, then fetching/formatting, and finally integration with the existing router.

## Tasks

- [x] 1. Set up project structure and core data models
  - Create `multi_agent_salesforce/metadata/` directory for new components
  - Create `multi_agent_salesforce/metadata/__init__.py` with module exports
  - Define data models in `multi_agent_salesforce/metadata/models.py`:
    - `MetadataTypeInfo` dataclass
    - `MetadataExtractionResult` dataclass
    - `MetadataFetchResult` dataclass
    - `CacheEntry` dataclass
  - Create `tests/unit/metadata/` directory for unit tests
  - Create `tests/integration/metadata/` directory for integration tests
  - _Requirements: All requirements (foundational)_

- [ ]* 1.1 Write unit tests for data models
  - Test dataclass instantiation and field validation
  - Test serialization/deserialization if needed
  - _Requirements: All requirements (foundational)_

- [ ] 2. Implement Metadata Type Registry
  - [x] 2.1 Create `multi_agent_salesforce/metadata/registry.py` with `MetadataTypeRegistry` class
    - Implement `__init__(self, sf_client: Salesforce)` constructor
    - Implement `refresh(self) -> None` method to call describeMetadata() API
    - Implement `get_type_info(self, type_name: str) -> Optional[MetadataTypeInfo]` method
    - Implement `get_all_types(self) -> List[str]` method
    - Implement `is_tooling_api_type(self, type_name: str) -> bool` method
    - Add logic to determine API method (Tooling vs Metadata) based on type name
    - Handle describeMetadata() failures with fallback to minimal default type list
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

  - [ ]* 2.2 Write unit tests for MetadataTypeRegistry
    - Test refresh() with mock describeMetadata() response
    - Test get_type_info() for existing and non-existing types
    - Test get_all_types() returns complete list
    - Test is_tooling_api_type() correctly identifies Tooling API types
    - Test error handling when describeMetadata() fails
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [ ] 3. Implement Metadata Cache
  - [x] 3.1 Create `multi_agent_salesforce/metadata/cache.py` with `MetadataCache` class
    - Implement `__init__(self)` constructor
    - Implement `get(self, key: str) -> Optional[List[Dict]]` method
    - Implement `set(self, key: str, data: List[Dict]) -> None` method
    - Implement `clear(self) -> None` method to clear all cache
    - Implement `clear_org(self, org_id: str) -> None` method to clear org-specific cache
    - Add cache key generation logic: `{org_id}:{metadata_type}:{object_name or 'all'}`
    - Store cache entries with timestamps
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

  - [ ]* 3.2 Write unit tests for MetadataCache
    - Test cache hit and miss scenarios
    - Test cache key generation
    - Test clear() removes all entries
    - Test clear_org() removes only org-specific entries
    - Test timestamp storage and retrieval
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 4. Create mock data fixtures
  - Create `tests/fixtures/metadata/` directory
  - Create `mock_describe_metadata.json` with realistic describeMetadata() response (100+ types)
  - Create `mock_tooling_api_responses.json` with sample responses for ApexClass, Flow, ApexTrigger, etc.
  - Create `mock_metadata_api_responses.json` with sample responses for ValidationRule, WorkflowRule, CustomLabel, etc.
  - Ensure mock data includes realistic field names, values, and structures
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [ ] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Implement Fuzzy Metadata Type Matcher
  - [x] 6.1 Create `multi_agent_salesforce/metadata/matcher.py` with `FuzzyMetadataMatcher` class
    - Implement `__init__(self, registry: MetadataTypeRegistry)` constructor
    - Implement `match(self, user_input: str) -> Optional[str]` method
    - Implement `_load_aliases(self) -> Dict[str, str]` method with common aliases
    - Implement `_fuzzy_match(self, input: str, threshold: float = 0.7) -> Optional[str]` method
    - Add exact match logic (case-insensitive)
    - Add common alias matching (flows → Flow, lwc → LightningComponentBundle, etc.)
    - Add fuzzy string matching using Levenshtein distance with 0.7 threshold
    - Log alternatives at DEBUG level when multiple matches found
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

  - [ ]* 6.2 Write unit tests for FuzzyMetadataMatcher
    - Test exact matches (case-insensitive)
    - Test common alias matching
    - Test fuzzy matching with various similarity thresholds
    - Test plural form handling (flows → Flow, apex classes → ApexClass)
    - Test no match scenario (returns None)
    - Test multiple match scenario (returns top match)
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [ ] 7. Implement LLM Metadata Type Extractor
  - [x] 7.1 Create `multi_agent_salesforce/metadata/extractor.py` with `LLMMetadataExtractor` class
    - Implement `__init__(self, llm_client: LLMClient, registry: MetadataTypeRegistry)` constructor
    - Implement `extract(self, query: str) -> MetadataExtractionResult` method
    - Create LLM prompt template for metadata type extraction
    - Use `llm_client.generate_json_with_fallback()` for structured extraction
    - Validate extracted type against registry
    - Return confidence score (0.0-1.0)
    - Handle ambiguous queries by returning most likely type
    - Return None when confidence is below 0.3
    - Log extraction at DEBUG level with confidence score
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

  - [ ]* 7.2 Write unit tests for LLMMetadataExtractor
    - Test extraction with clear queries ("show me all flows")
    - Test extraction with ambiguous queries
    - Test confidence scoring logic
    - Test object-scoped extraction ("validation rules for Account")
    - Test low confidence scenario (< 0.3 returns None)
    - Test validation against registry
    - Mock LLM client responses
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

- [ ] 8. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 9. Implement Generic Metadata Fetcher
  - [x] 9.1 Create `multi_agent_salesforce/metadata/fetcher.py` with `GenericMetadataFetcher` class
    - Implement `__init__(self, sf_client: Salesforce, registry: MetadataTypeRegistry, cache: MetadataCache)` constructor
    - Implement `fetch(self, metadata_type: str, object_name: Optional[str] = None, mode: str = "live") -> MetadataFetchResult` method
    - Add cache check logic at start of fetch()
    - Determine API method from registry (Tooling vs Metadata)
    - Route to appropriate fetch method based on mode and API type
    - Return MetadataFetchResult with source, count, and fetch time
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 10.1, 10.2, 10.3, 10.4, 10.5_

  - [x] 9.2 Implement Tooling API fetching in GenericMetadataFetcher
    - Implement `_fetch_tooling_api(self, metadata_type: str, object_name: Optional[str]) -> List[Dict]` method
    - Construct generic SOQL query: `SELECT FIELDS(ALL) FROM {metadata_type} LIMIT 200`
    - Add WHERE clause for object-scoped queries
    - Handle authentication errors with clear messages
    - Handle rate limit errors with appropriate messages
    - Add 5 second timeout for API calls
    - Log API endpoint, query, and response time at INFO level
    - _Requirements: 4.2, 10.1, 10.2, 10.3_

  - [x] 9.3 Implement Metadata API fetching in GenericMetadataFetcher
    - Implement `_fetch_metadata_api(self, metadata_type: str, object_name: Optional[str]) -> List[Dict]` method
    - Use listMetadata() call with specified metadata type
    - Handle folder-based types with object_name as folder
    - Handle authentication errors with clear messages
    - Handle rate limit errors with appropriate messages
    - Add 5 second timeout for API calls
    - Log API endpoint, query, and response time at INFO level
    - _Requirements: 4.3, 10.2, 10.4, 10.5_

  - [x] 9.4 Implement mock mode fetching in GenericMetadataFetcher
    - Implement `_fetch_mock(self, metadata_type: str, object_name: Optional[str]) -> List[Dict]` method
    - Load mock data from fixtures based on metadata_type
    - Filter mock data by object_name if specified
    - Return at least 3 sample items for any requested type
    - Complete requests within 100 milliseconds
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

  - [ ]* 9.5 Write unit tests for GenericMetadataFetcher
    - Test cache hit scenario (no API call made)
    - Test cache miss scenario (API call made)
    - Test Tooling API query construction
    - Test Metadata API query construction
    - Test object-scoped filtering
    - Test mock mode responses
    - Test authentication error handling
    - Test rate limit error handling
    - Test timeout handling
    - Mock Salesforce API clients
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 7.1, 7.2, 7.3, 7.4, 7.5, 10.1, 10.2, 10.3, 10.4, 10.5_

- [ ] 10. Implement Adaptive Metadata Formatter
  - [x] 10.1 Create `multi_agent_salesforce/metadata/formatter.py` with `AdaptiveMetadataFormatter` class
    - Implement `format(self, result: MetadataFetchResult) -> str` method
    - Implement `_format_header(self, metadata_type: str, count: int, source: str) -> str` method
    - Implement `_format_item(self, item: Dict[str, Any]) -> str` method
    - Implement `_format_field_name(self, field_name: str) -> str` method for camelCase → Title Case conversion
    - Implement `_format_field_value(self, field_name: str, value: Any) -> str` method
    - Format booleans as "Yes/No" or "Active/Inactive" based on field name
    - Format timestamps as ISO 8601 (YYYY-MM-DD HH:MM:SS)
    - Skip null fields
    - Show first 20 items with pagination message if more exist
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 11.1, 11.2, 11.3, 11.4, 11.5_

  - [ ]* 10.2 Write unit tests for AdaptiveMetadataFormatter
    - Test header formatting
    - Test field name conversion (camelCase → Title Case)
    - Test boolean formatting (Yes/No, Active/Inactive)
    - Test timestamp formatting (ISO 8601)
    - Test null field skipping
    - Test pagination (>20 items shows message)
    - Test various metadata types with different field structures
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 11.1, 11.2, 11.3, 11.4, 11.5_

- [ ] 11. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 12. Implement error handling and user feedback
  - [x] 12.1 Create `multi_agent_salesforce/metadata/errors.py` with error handling utilities
    - Create custom exception classes for metadata operations
    - Implement error message generation for each error category:
      - Metadata type not found (with fuzzy suggestions)
      - Authentication failure (with suggested actions)
      - API rate limit (with retry guidance)
      - No results found (with alternative query suggestions)
      - Object not found (with available object suggestions)
      - API timeout (with troubleshooting guidance)
    - Add error logging with full stack trace
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

  - [ ]* 12.2 Write unit tests for error handling
    - Test each error category message generation
    - Test fuzzy suggestion logic for unknown types
    - Test error logging functionality
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

- [ ] 13. Integrate with existing Router
  - [x] 13.1 Update `multi_agent_salesforce/router.py` to detect metadata queries
    - Import LLMMetadataExtractor
    - Add metadata query detection in route() method
    - Check extraction confidence threshold (>= 0.3)
    - Route to salesforce_metadata handler with metadata_type and object_name params
    - Ensure backward compatibility with existing routing logic
    - _Requirements: 9.1, 9.2, 17.1, 17.2, 17.3, 17.4, 17.5_

  - [x] 13.2 Create or update SalesforceMetadataHandler
    - Create `multi_agent_salesforce/handlers/metadata_handler.py` if it doesn't exist
    - Implement `handle_salesforce_metadata()` function with signature:
      - `query: str`
      - `metadata_type: Optional[str] = None`
      - `object_name: Optional[str] = None`
      - `mode: str = "live"`
    - When metadata_type is None, delegate to existing object fetching logic (backward compatibility)
    - When metadata_type is specified, use GenericMetadataFetcher and AdaptiveMetadataFormatter
    - Handle errors and return formatted error messages
    - _Requirements: 9.3, 9.4, 9.5, 17.1, 17.2, 17.3, 17.4, 17.5_

  - [ ]* 13.3 Write unit tests for Router integration
    - Test metadata query detection
    - Test routing to metadata handler with correct params
    - Test backward compatibility (object queries still work)
    - Test confidence threshold behavior
    - Mock LLMMetadataExtractor
    - _Requirements: 9.1, 9.2, 17.1, 17.2, 17.3, 17.4, 17.5_

  - [ ]* 13.4 Write unit tests for SalesforceMetadataHandler
    - Test handler with metadata_type specified
    - Test handler with metadata_type as None (backward compatibility)
    - Test error handling and error message formatting
    - Mock GenericMetadataFetcher and AdaptiveMetadataFormatter
    - _Requirements: 9.3, 9.4, 9.5, 17.1, 17.2, 17.3, 17.4, 17.5_

- [x] 14. Add session state management
  - Update UI code to initialize MetadataTypeRegistry in session state on org connection
  - Update UI code to initialize MetadataCache in session state
  - Add registry refresh on "Test Connection" button click
  - Add cache clearing on "Test Connection" button click
  - Add cache clearing on mode switch (mock ↔ live)
  - Store registry in `st.session_state.metadata_registry`
  - Store cache in `st.session_state.metadata_cache`
  - _Requirements: 1.5, 6.3, 6.4, 15.1, 15.2, 15.3, 15.4, 15.5_

- [ ] 15. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 16. Add comprehensive logging
  - Add DEBUG level logging for:
    - LLM extraction with confidence scores
    - Cache hits with cache age
    - Fuzzy matcher alternatives
  - Add INFO level logging for:
    - API endpoint, query, and response time
    - Registry refresh operations
  - Add WARNING level logging for:
    - Low confidence LLM extractions (< 0.5)
  - Add ERROR level logging for:
    - All errors with full stack trace
  - Ensure no passwords or security tokens are logged
  - _Requirements: 16.1, 16.2, 16.3, 16.4, 16.5_

- [x] 17. Implement object-scoped metadata queries
  - Update GenericMetadataFetcher to support object-scoped filtering
  - Add WHERE clause logic for Tooling API queries
  - Add folder filtering logic for Metadata API queries
  - Handle ambiguous object names (multiple matches)
  - Handle non-existent objects with clear error messages
  - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5_

- [ ]* 17.1 Write unit tests for object-scoped queries
  - Test object-scoped Tooling API queries
  - Test object-scoped Metadata API queries
  - Test ambiguous object name handling
  - Test non-existent object error handling
  - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5_

- [ ] 18. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ]* 19. Write integration tests
  - [ ]* 19.1 Write end-to-end mock mode integration test
    - Test complete flow from query to formatted response
    - Test various metadata types (ApexClass, Flow, ValidationRule, etc.)
    - Test object-scoped queries
    - Test cache behavior (first call vs second call)
    - Test error scenarios
    - _Requirements: All requirements_

  - [ ]* 19.2 Write end-to-end live mode integration test (requires Salesforce sandbox)
    - Test actual API calls to Salesforce sandbox
    - Test authentication
    - Test rate limiting behavior (if possible)
    - Test large result sets
    - Mark as integration test (skip in CI if no sandbox available)
    - _Requirements: All requirements_

- [x] 20. Add performance optimizations
  - Implement lazy loading for describeMetadata (only call on first metadata query)
  - Add pagination for large result sets (limit to 200 results)
  - Add timeout handling (5 seconds for API calls, 200ms for LLM extraction)
  - Verify cache is working correctly to avoid redundant API calls
  - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5_

- [ ]* 21. Write documentation
  - Create `multi_agent_salesforce/metadata/README.md` with:
    - Feature overview
    - Architecture diagram
    - Component descriptions
    - Usage examples
    - Error handling guide
    - Performance considerations
  - Add docstrings to all public methods
  - Add inline comments for complex logic
  - _Requirements: All requirements_

- [x] 22. Final integration and testing
  - Test feature end-to-end in UI (simple_chat.py)
  - Test backward compatibility (existing object queries still work)
  - Test various metadata types in both mock and live mode
  - Test error scenarios and user feedback
  - Test performance (response times within targets)
  - Verify logging is working correctly
  - _Requirements: All requirements_

- [ ] 23. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Unit tests validate specific components and edge cases
- Integration tests validate end-to-end functionality
- The implementation follows a bottom-up approach: infrastructure → extraction/matching → fetching/formatting → integration
- Mock data fixtures enable testing without Salesforce org connection
- Session state management integrates with existing Streamlit UI
- Backward compatibility ensures existing functionality continues to work
