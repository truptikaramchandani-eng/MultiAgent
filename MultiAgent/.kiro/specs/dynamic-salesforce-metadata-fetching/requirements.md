# Requirements Document

## Introduction

This feature extends the existing Salesforce integration to dynamically fetch ANY Salesforce component or metadata type based on user queries, not just objects. Currently, the system only fetches Salesforce objects (standard + custom) when users connect to an org. This enhancement enables users to query for ANY of the 100+ Salesforce metadata types through natural language queries without hardcoding specific types.

The system will use LLM-based natural language understanding to extract metadata types from user queries, Salesforce describeMetadata() API to dynamically discover all available metadata types in the connected org, and generic adaptive formatting to display any metadata type. This fully dynamic approach eliminates the need for hardcoded metadata type lists and component-specific handlers, making the system future-proof and adaptable to new Salesforce releases.

## Glossary

- **Metadata_Fetcher**: The component responsible for retrieving Salesforce metadata using Metadata API or Tooling API
- **LLM_Extractor**: The component that uses LLM to extract Salesforce metadata type names from natural language queries
- **Metadata_Type_Registry**: Dynamic registry of all available metadata types discovered from Salesforce describeMetadata() API
- **Fuzzy_Matcher**: The component that matches user input variations to official Salesforce metadata type names
- **Adaptive_Formatter**: The component that dynamically formats any metadata type based on returned fields without hardcoded formatters
- **Metadata_Cache**: Session-level storage for fetched metadata to avoid redundant API calls
- **Tooling_API**: Salesforce API for accessing metadata about code components (Apex, LWC, Triggers)
- **Metadata_API**: Salesforce API for accessing configuration metadata (Flows, Validation Rules, Layouts)
- **Metadata_Type**: A category of Salesforce metadata dynamically discovered from the org (e.g., ApexClass, Flow, ValidationRule, PlatformEventChannel)
- **Session_State**: Streamlit session storage for caching metadata during user session
- **Router**: The existing query routing component that classifies and routes user queries
- **DescribeMetadata_API**: Salesforce API that returns all available metadata types in the connected org

## Requirements

### Requirement 1: Dynamic Metadata Type Discovery

**User Story:** As a user, I want the system to automatically discover all available metadata types in my Salesforce org, so that I can query for any component type without the system needing hardcoded type lists.

#### Acceptance Criteria

1. WHEN a Salesforce org connection is established, THE Metadata_Fetcher SHALL call describeMetadata() API to retrieve all available Metadata_Types in the org
2. WHEN describeMetadata() returns results, THE Metadata_Type_Registry SHALL store the list of available Metadata_Types with their API access methods (Metadata API or Tooling API)
3. WHEN describeMetadata() fails, THE Metadata_Fetcher SHALL return an error message with suggested actions and fall back to a minimal default type list
4. THE Metadata_Type_Registry SHALL store at least 100 Metadata_Types for a typical Salesforce org (including ApexClass, Flow, ValidationRule, PlatformEventChannel, CustomLabel, EmailTemplate, etc.)
5. WHEN a user switches orgs or clicks "Test Connection", THE Metadata_Type_Registry SHALL refresh by calling describeMetadata() again

### Requirement 2: LLM-Based Metadata Type Extraction

**User Story:** As a user, I want to ask for metadata in natural language (e.g., "show me all flows", "list email templates"), so that I don't need to know exact Salesforce API names.

#### Acceptance Criteria

1. WHEN a user query contains metadata type references in natural language, THE LLM_Extractor SHALL extract the intended Salesforce Metadata_Type name (e.g., "flows" → "Flow", "apex classes" → "ApexClass")
2. WHEN a user query contains object-specific metadata keywords (e.g., "validation rules for Account"), THE LLM_Extractor SHALL extract both the Metadata_Type and the target object name
3. WHEN a user query is ambiguous, THE LLM_Extractor SHALL return the most likely Metadata_Type with a confidence score
4. WHEN LLM extraction confidence is below 0.3, THE LLM_Extractor SHALL return None and route the query to the general_qa handler
5. THE LLM_Extractor SHALL use the Metadata_Type_Registry to validate that extracted types exist in the connected org

### Requirement 3: Fuzzy Metadata Type Matching

**User Story:** As a user, I want the system to understand variations in how I refer to metadata types (e.g., "flows", "flow definitions", "process flows"), so that I don't need to use exact terminology.

#### Acceptance Criteria

1. WHEN a user query contains plural forms (e.g., "flows", "apex classes"), THE Fuzzy_Matcher SHALL match them to singular Salesforce Metadata_Type names (e.g., "Flow", "ApexClass")
2. WHEN a user query contains common variations (e.g., "lwc" → "LightningComponentBundle", "validation rules" → "ValidationRule"), THE Fuzzy_Matcher SHALL map them to official Metadata_Type names
3. WHEN a user query contains partial matches (e.g., "platform events" → "PlatformEventChannel"), THE Fuzzy_Matcher SHALL use fuzzy string matching with a threshold of 0.7 similarity
4. WHEN multiple Metadata_Types match with similar scores, THE Fuzzy_Matcher SHALL return the top match and log alternatives at DEBUG level
5. WHEN no match is found above the threshold, THE Fuzzy_Matcher SHALL return None and suggest available Metadata_Types from the Metadata_Type_Registry

### Requirement 4: Generic Metadata Fetching

**User Story:** As a developer, I want a single generic metadata fetcher that works for any metadata type, so that the system doesn't need type-specific fetching logic.

#### Acceptance Criteria

1. WHEN fetching any Metadata_Type, THE Metadata_Fetcher SHALL determine the appropriate API (Tooling API or Metadata API) from the Metadata_Type_Registry
2. WHEN using Tooling API, THE Metadata_Fetcher SHALL construct a generic SOQL query to retrieve all records of the specified Metadata_Type
3. WHEN using Metadata API, THE Metadata_Fetcher SHALL call listMetadata() with the specified Metadata_Type
4. WHEN API authentication fails, THE Metadata_Fetcher SHALL return an error message with suggested actions
5. WHEN API rate limits are exceeded, THE Metadata_Fetcher SHALL return an error message indicating rate limit status

### Requirement 5: Adaptive Metadata Formatting

**User Story:** As a user, I want metadata to be formatted in a readable way regardless of type, so that I can understand any metadata type without custom formatters.

#### Acceptance Criteria

1. WHEN displaying any Metadata_Type, THE Adaptive_Formatter SHALL automatically detect available fields in the API response
2. WHEN formatting metadata records, THE Adaptive_Formatter SHALL display all non-null fields as markdown bullet points
3. WHEN a field name contains camelCase, THE Adaptive_Formatter SHALL convert it to Title Case with spaces (e.g., "ApiVersion" → "API Version")
4. WHEN a field value is a boolean, THE Adaptive_Formatter SHALL display it as "Yes/No" or "Active/Inactive" based on field name
5. WHEN a field value is a timestamp, THE Adaptive_Formatter SHALL format it in ISO 8601 format (YYYY-MM-DD HH:MM:SS)

### Requirement 6: Metadata Caching

**User Story:** As a user, I want metadata to be cached during my session, so that repeated queries don't make redundant API calls and responses are faster.

#### Acceptance Criteria

1. WHEN metadata is fetched for a Metadata_Type, THE Metadata_Cache SHALL store the results in Session_State with a cache key combining org_id and Metadata_Type
2. WHEN a user queries for the same Metadata_Type within the same session, THE Metadata_Fetcher SHALL retrieve data from Metadata_Cache instead of making a new API call
3. WHEN a user clicks "Test Connection" button, THE Metadata_Cache SHALL clear all cached metadata for that org
4. WHEN a user switches between mock and live mode, THE Metadata_Cache SHALL clear all cached metadata
5. THE Metadata_Cache SHALL store metadata with a timestamp indicating when it was fetched

### Requirement 7: Mock Mode Support

**User Story:** As a developer, I want mock data for metadata types, so that I can test the feature without connecting to a real Salesforce org.

#### Acceptance Criteria

1. WHEN mode is "mock", THE Metadata_Fetcher SHALL use describeMetadata() mock response to return a realistic list of 100+ available Metadata_Types
2. WHEN mode is "mock", THE Metadata_Fetcher SHALL return at least 3 sample items for any requested Metadata_Type
3. WHEN mode is "mock" and object-specific metadata is requested, THE Metadata_Fetcher SHALL return mock data filtered to the specified object
4. THE mock data SHALL include realistic field names, values, and structures matching live Salesforce API responses
5. WHEN mode is "mock", THE Metadata_Fetcher SHALL complete requests within 100 milliseconds

### Requirement 8: Error Handling and User Feedback

**User Story:** As a user, I want clear error messages when metadata fetching fails, so that I can understand what went wrong and how to fix it.

#### Acceptance Criteria

1. WHEN a Metadata_Type is not found in the Metadata_Type_Registry, THE Adaptive_Formatter SHALL return an error message suggesting similar available Metadata_Types using fuzzy matching
2. WHEN API authentication fails, THE Adaptive_Formatter SHALL return an error message with suggested actions (check credentials, verify security token, try reconnecting)
3. WHEN no components are found for a requested Metadata_Type, THE Adaptive_Formatter SHALL return a message indicating zero results and suggest alternative queries
4. WHEN an object-specific query targets a non-existent object, THE Adaptive_Formatter SHALL return an error message indicating the object was not found
5. WHEN any error occurs, THE system SHALL log the error with full stack trace for debugging

### Requirement 9: Router Integration

**User Story:** As a developer, I want the new metadata fetching capability to integrate seamlessly with the existing query router, so that users can access it through the same chat interface.

#### Acceptance Criteria

1. THE Router SHALL use LLM_Extractor to detect metadata type queries in user input
2. WHEN a metadata type query is detected, THE Router SHALL route it to the SalesforceMetadataHandler with metadata_type parameter
3. THE SalesforceMetadataHandler SHALL accept an optional metadata_type parameter to distinguish between object queries and metadata queries
4. WHEN metadata_type is None, THE SalesforceMetadataHandler SHALL default to existing object fetching behavior (backward compatibility)
5. WHEN metadata_type is specified, THE SalesforceMetadataHandler SHALL delegate to the Metadata_Fetcher and Adaptive_Formatter

### Requirement 10: Live Mode Generic API Calls

**User Story:** As a user, I want to fetch real metadata from my connected Salesforce org for any metadata type, so that I can explore my actual org configuration.

#### Acceptance Criteria

1. WHEN mode is "live" and Metadata_Type uses Tooling API, THE Metadata_Fetcher SHALL execute a generic SOQL query "SELECT * FROM {Metadata_Type} LIMIT 200"
2. WHEN mode is "live" and Metadata_Type uses Metadata API, THE Metadata_Fetcher SHALL execute listMetadata() call with the specified Metadata_Type
3. WHEN mode is "live" and fetching object-scoped metadata, THE Metadata_Fetcher SHALL add appropriate WHERE clause to filter by object name
4. WHEN mode is "live" and org_type is "sandbox", THE Metadata_Fetcher SHALL connect to test.salesforce.com domain
5. WHEN mode is "live" and org_type is "production", THE Metadata_Fetcher SHALL connect to login.salesforce.com domain

### Requirement 11: Response Formatting

**User Story:** As a user, I want metadata responses to be well-formatted and easy to read, so that I can quickly understand the information.

#### Acceptance Criteria

1. WHEN displaying a list of metadata items, THE Adaptive_Formatter SHALL format the output with a header showing the Metadata_Type and total count
2. WHEN displaying metadata details, THE Adaptive_Formatter SHALL use markdown bullet points for each attribute
3. WHEN displaying more than 20 items, THE Adaptive_Formatter SHALL show the first 20 and indicate the total count with a message "(Showing 20 of N)"
4. WHEN displaying timestamps, THE Adaptive_Formatter SHALL format them in ISO 8601 format (YYYY-MM-DD HH:MM:SS)
5. WHEN displaying boolean values, THE Adaptive_Formatter SHALL use "Yes/No" or "Active/Inactive" instead of "True/False"

### Requirement 12: Performance Requirements

**User Story:** As a user, I want metadata queries to complete quickly, so that I can explore my org efficiently.

#### Acceptance Criteria

1. WHEN fetching metadata in mock mode, THE Metadata_Fetcher SHALL complete within 100 milliseconds
2. WHEN fetching metadata in live mode from cache, THE Metadata_Fetcher SHALL complete within 50 milliseconds
3. WHEN fetching metadata in live mode with API call, THE Metadata_Fetcher SHALL complete within 5 seconds or return a timeout error
4. WHEN fetching large result sets (>100 items), THE Metadata_Fetcher SHALL implement pagination to limit API response size
5. THE LLM_Extractor SHALL extract metadata types within 200 milliseconds

### Requirement 13: Dynamic Extensibility

**User Story:** As a developer, I want the system to automatically support new Salesforce metadata types without code changes, so that it stays current with Salesforce releases.

#### Acceptance Criteria

1. WHEN Salesforce introduces a new Metadata_Type, THE system SHALL automatically discover it via describeMetadata() without code changes
2. WHEN a new Metadata_Type is discovered, THE Adaptive_Formatter SHALL automatically format it using generic field detection
3. THE Metadata_Type_Registry SHALL be refreshed on each org connection to capture new types
4. THE Fuzzy_Matcher SHALL automatically learn new type names from the Metadata_Type_Registry
5. THE system SHALL NOT require hardcoded type lists, handler registries, or type-specific formatters

### Requirement 14: Object-Scoped Metadata Queries

**User Story:** As a user, I want to query for metadata specific to an object (e.g., "validation rules for Account"), so that I can focus on relevant components.

#### Acceptance Criteria

1. WHEN a query contains both a Metadata_Type and an object name, THE LLM_Extractor SHALL extract both values
2. WHEN fetching object-scoped metadata, THE Metadata_Fetcher SHALL filter results to only include components related to the specified object
3. WHEN an object name is ambiguous (matches multiple objects), THE Adaptive_Formatter SHALL return results for all matching objects with a disambiguation message
4. WHEN object-scoped metadata returns zero results, THE Adaptive_Formatter SHALL indicate whether the object exists but has no components, or the object was not found
5. THE Metadata_Fetcher SHALL support object-scoped queries for any Metadata_Type that has object relationships

### Requirement 15: Integration with Existing UI

**User Story:** As a user, I want to access metadata fetching through the existing chat interface, so that I don't need to learn a new interface.

#### Acceptance Criteria

1. THE simple_chat.py interface SHALL support metadata queries without any UI changes
2. WHEN metadata is fetched, THE chat interface SHALL display the formatted response in the chat message area
3. WHEN metadata fetching fails, THE chat interface SHALL display the error message with suggested actions
4. THE sidebar configuration (mode, org_type, credentials) SHALL apply to metadata fetching queries
5. WHEN "Test Connection" is clicked, THE system SHALL clear metadata cache and refresh the Metadata_Type_Registry

### Requirement 16: Logging and Debugging

**User Story:** As a developer, I want comprehensive logging for metadata operations, so that I can debug issues and monitor system behavior.

#### Acceptance Criteria

1. WHEN a metadata query is processed, THE LLM_Extractor SHALL log the detected Metadata_Type and confidence score at DEBUG level
2. WHEN metadata is fetched from API, THE Metadata_Fetcher SHALL log the API endpoint, query, and response time at INFO level
3. WHEN metadata is fetched from cache, THE Metadata_Fetcher SHALL log the cache hit with cache age at DEBUG level
4. WHEN an error occurs, THE system SHALL log the full error with stack trace at ERROR level
5. WHEN LLM extraction confidence is below 0.5, THE LLM_Extractor SHALL log the query for review at WARNING level

### Requirement 17: Backward Compatibility

**User Story:** As a user, I want existing object queries to continue working as before, so that the new feature doesn't break existing functionality.

#### Acceptance Criteria

1. WHEN a user queries "list objects" or "show objects", THE system SHALL return object metadata as it currently does
2. WHEN a user queries "describe Account", THE system SHALL return object field details as it currently does
3. THE existing SalesforceMetadataHandler.handle() method signature SHALL remain unchanged
4. THE existing Router intent patterns for "salesforce_org" SHALL continue to work
5. WHEN metadata_type is not specified, THE SalesforceMetadataHandler SHALL execute the existing object fetching logic
