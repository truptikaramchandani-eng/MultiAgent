# Design Document: Salesforce Org Explorer

## Overview

The Salesforce Org Explorer is a new interactive mode in the Streamlit UI that allows users to browse and explore their Salesforce organization's metadata directly. This feature provides a read-only, hierarchical view of objects, fields, and relationships without requiring a full requirement analysis workflow. It reuses the existing `fetch_metadata()` function from `shared_tools/salesforce_tool.py` and integrates seamlessly with the current UI architecture.

## Main Algorithm/Workflow

```mermaid
sequenceDiagram
    participant User
    participant UI as Streamlit UI
    participant SF as Salesforce Tool
    participant Helper as Metadata Helper
    
    User->>UI: Select "Org Explorer" mode
    User->>UI: Click "Load Metadata"
    UI->>SF: fetch_metadata(username, password, token, mode)
    SF-->>UI: metadata dict
    UI->>Helper: format metadata for display
    Helper-->>UI: formatted data
    UI->>User: Display objects list
    User->>UI: Click to expand object
    UI->>User: Show fields and relationships
```

## Architecture

```mermaid
graph TD
    A[rag_app.py] -->|adds mode| B[render_org_explorer_mode]
    B -->|calls| C[salesforce_tool.fetch_metadata]
    B -->|uses| D[metadata_helper.summarize_metadata]
    B -->|displays| E[Streamlit Components]
    E -->|expanders| F[Object Details]
    E -->|dataframes| G[Field Tables]
    E -->|text| H[Relationships]
```

## Components and Interfaces

### Component 1: UI Mode Handler

**Purpose**: Render the Org Explorer mode in the Streamlit UI

**Interface**:
```python
def render_org_explorer_mode(
    username: str,
    password: str,
    security_token: str,
    sf_mode: str
) -> None:
    """Render the Salesforce Org Explorer interface.
    
    Args:
        username: Salesforce username
        password: Salesforce password
        security_token: Salesforce security token (required for live mode)
        sf_mode: Connection mode ('mock' or 'live')
    """
```

**Responsibilities**:
- Display "Load Metadata" button
- Call `fetch_metadata()` when button is clicked
- Handle loading states and errors
- Organize metadata display into collapsible sections
- Format fields as interactive tables
- Display relationships as readable lists

### Component 2: Metadata Fetcher (Existing)

**Purpose**: Retrieve Salesforce org metadata

**Interface**:
```python
def fetch_metadata(
    username: str,
    password: str,
    security_token: str | None = None,
    mode: str = "mock"
) -> dict:
    """Fetch Salesforce metadata.
    
    Returns:
        dict: {
            "objects": list[str],
            "fields": dict[str, list[dict]],
            "relationships": list[str]
        }
    """
```

**Responsibilities**:
- Authenticate with Salesforce
- Retrieve object, field, and relationship metadata
- Return structured metadata dictionary

### Component 3: Metadata Helper (Existing)

**Purpose**: Format and summarize metadata for display

**Interface**:
```python
def summarize_metadata(metadata: dict) -> dict:
    """Summarize metadata for display.
    
    Returns:
        dict: {
            "object_count": int,
            "objects": list[str],
            "fields_per_object": dict[str, int],
            "relationship_count": int,
            "sample_relationships": list[str]
        }
    """
```

**Responsibilities**:
- Count objects and relationships
- Summarize field counts per object
- Provide sample relationships

## Data Models

### Metadata Structure

```python
MetadataDict = {
    "objects": list[str],  # List of object names
    "fields": dict[str, list[FieldDict]],  # Object name -> fields
    "relationships": list[str]  # Relationship descriptions
}

FieldDict = {
    "name": str,  # Field name
    "type": str,  # Field type (string, picklist, reference, etc.)
    "nillable": bool  # Whether field can be null
}
```

**Validation Rules**:
- `objects` must be a non-empty list of strings
- `fields` keys must match object names in `objects` list
- Each field must have `name`, `type`, and `nillable` properties
- `relationships` must be list of strings in format "Object1 -> Object2 (FieldName)"

### UI State Model

```python
OrgExplorerState = {
    "metadata_loaded": bool,  # Whether metadata has been fetched
    "metadata": MetadataDict | None,  # Cached metadata
    "error": str | None,  # Error message if fetch failed
    "loading": bool  # Whether currently loading
}
```

**Validation Rules**:
- `metadata` is None when `metadata_loaded` is False
- `error` is None when fetch succeeds
- `loading` is True only during fetch operation

## Algorithmic Pseudocode

### Main Rendering Algorithm

```pascal
ALGORITHM renderOrgExplorer(username, password, security_token, sf_mode)
INPUT: username, password, security_token, sf_mode (connection parameters)
OUTPUT: None (renders UI)

BEGIN
  DISPLAY header "🔍 Salesforce Org Explorer"
  DISPLAY description "Browse your Salesforce org metadata"
  
  // Initialize session state
  IF 'org_metadata' NOT IN session_state THEN
    session_state.org_metadata ← None
  END IF
  
  // Load metadata button
  IF BUTTON_CLICKED("🔄 Load Metadata") THEN
    ASSERT username IS NOT EMPTY AND password IS NOT EMPTY
    
    IF sf_mode = "live" THEN
      ASSERT security_token IS NOT EMPTY
    END IF
    
    TRY
      DISPLAY spinner "Loading Salesforce metadata..."
      metadata ← fetch_metadata(username, password, security_token, sf_mode)
      session_state.org_metadata ← metadata
      DISPLAY success "✅ Metadata loaded successfully"
    CATCH error
      DISPLAY error "❌ Failed to load metadata: " + error.message
      RETURN
    END TRY
  END IF
  
  // Display metadata if loaded
  IF session_state.org_metadata IS NOT None THEN
    displayMetadata(session_state.org_metadata)
  ELSE
    DISPLAY info "Click 'Load Metadata' to explore your Salesforce org"
  END IF
END
```

**Preconditions**:
- Streamlit session state is initialized
- Connection parameters are provided
- `fetch_metadata` function is available

**Postconditions**:
- UI is rendered with appropriate content
- Session state contains metadata if successfully loaded
- Error messages displayed if fetch fails

**Loop Invariants**: N/A (no loops in main algorithm)

### Metadata Display Algorithm

```pascal
ALGORITHM displayMetadata(metadata)
INPUT: metadata (MetadataDict)
OUTPUT: None (renders UI components)

BEGIN
  ASSERT metadata IS NOT None
  ASSERT metadata.objects IS NOT EMPTY
  
  // Display summary metrics
  col1, col2, col3 ← CREATE_COLUMNS(3)
  
  WITH col1 DO
    DISPLAY metric "Objects" value metadata.objects.length
  END WITH
  
  WITH col2 DO
    total_fields ← SUM(metadata.fields[obj].length FOR obj IN metadata.objects)
    DISPLAY metric "Total Fields" value total_fields
  END WITH
  
  WITH col3 DO
    DISPLAY metric "Relationships" value metadata.relationships.length
  END WITH
  
  DISPLAY divider
  
  // Display objects with expandable details
  FOR each object IN metadata.objects DO
    ASSERT object IN metadata.fields
    
    WITH EXPANDER(object + " (" + metadata.fields[object].length + " fields)") DO
      displayObjectDetails(object, metadata.fields[object], metadata.relationships)
    END WITH
  END FOR
  
  // Display relationships section
  WITH EXPANDER("🔗 All Relationships (" + metadata.relationships.length + ")") DO
    FOR each relationship IN metadata.relationships DO
      DISPLAY text "• " + relationship
    END FOR
  END WITH
END
```

**Preconditions**:
- metadata is valid MetadataDict
- metadata.objects is non-empty list
- All objects in metadata.objects have corresponding entries in metadata.fields

**Postconditions**:
- Summary metrics are displayed
- All objects are rendered with expandable sections
- Relationships section is displayed

**Loop Invariants**:
- All previously processed objects have been rendered
- metadata structure remains unchanged throughout iteration

### Object Details Display Algorithm

```pascal
ALGORITHM displayObjectDetails(object_name, fields, all_relationships)
INPUT: object_name (string), fields (list of FieldDict), all_relationships (list of strings)
OUTPUT: None (renders object details)

BEGIN
  ASSERT fields IS NOT EMPTY
  
  // Display fields as table
  DISPLAY subheader "📋 Fields"
  
  field_data ← EMPTY_LIST
  FOR each field IN fields DO
    ASSERT field.name IS NOT EMPTY
    ASSERT field.type IS NOT EMPTY
    
    nullable_icon ← "✓" IF field.nillable ELSE "✗"
    field_data.APPEND({
      "Field Name": field.name,
      "Type": field.type,
      "Nullable": nullable_icon
    })
  END FOR
  
  DISPLAY dataframe(field_data)
  
  // Filter and display relationships for this object
  object_relationships ← FILTER(all_relationships, 
    WHERE relationship STARTS_WITH object_name + " ->")
  
  IF object_relationships IS NOT EMPTY THEN
    DISPLAY subheader "🔗 Relationships"
    FOR each relationship IN object_relationships DO
      DISPLAY text "• " + relationship
    END FOR
  ELSE
    DISPLAY caption "No outgoing relationships"
  END IF
END
```

**Preconditions**:
- object_name is non-empty string
- fields is non-empty list of valid FieldDict objects
- all_relationships is list of relationship strings

**Postconditions**:
- Fields table is displayed with all field information
- Relationships section shows filtered relationships for this object
- UI components are properly formatted

**Loop Invariants**:
- All previously processed fields are added to field_data
- field_data structure remains consistent throughout iteration

## Key Functions with Formal Specifications

### Function 1: render_org_explorer_mode()

```python
def render_org_explorer_mode(
    username: str,
    password: str,
    security_token: str,
    sf_mode: str
) -> None:
    """Render the Salesforce Org Explorer interface."""
```

**Preconditions:**
- `username` is non-empty string
- `password` is non-empty string
- `sf_mode` is either "mock" or "live"
- If `sf_mode` is "live", `security_token` must be non-empty
- Streamlit session state is initialized

**Postconditions:**
- UI is rendered with org explorer interface
- If metadata loaded successfully, `st.session_state.org_metadata` contains valid MetadataDict
- If error occurs, error message is displayed to user
- No side effects on Salesforce org (read-only operation)

**Loop Invariants:** N/A (no loops in function signature)

### Function 2: _format_field_table()

```python
def _format_field_table(fields: list[dict]) -> pd.DataFrame:
    """Format field list as pandas DataFrame for display."""
```

**Preconditions:**
- `fields` is non-empty list
- Each field dict contains keys: "name", "type", "nillable"
- All field names are non-empty strings

**Postconditions:**
- Returns valid pandas DataFrame
- DataFrame has columns: "Field Name", "Type", "Nullable"
- Number of rows equals length of input fields list
- No mutations to input fields list

**Loop Invariants:**
- For field processing loop: All previously processed fields are added to DataFrame data structure

### Function 3: _filter_relationships()

```python
def _filter_relationships(
    object_name: str,
    relationships: list[str]
) -> list[str]:
    """Filter relationships to show only those originating from object_name."""
```

**Preconditions:**
- `object_name` is non-empty string
- `relationships` is list of strings (may be empty)
- Each relationship string follows format "Object1 -> Object2 (FieldName)"

**Postconditions:**
- Returns list of relationship strings
- All returned relationships start with `object_name + " ->"`
- Original relationships list is not mutated
- Returned list maintains order from input list

**Loop Invariants:**
- For filtering loop: All previously checked relationships that match criteria are in result list

## Example Usage

```python
# Example 1: Basic org explorer rendering
def run_ui():
    # ... sidebar configuration ...
    
    if mode_tab == "🔍 Salesforce Org Explorer":
        render_org_explorer_mode(
            username=username,
            password=password,
            security_token=security_token,
            sf_mode=sf_mode
        )

# Example 2: Metadata loading and display
def render_org_explorer_mode(username, password, security_token, sf_mode):
    st.subheader("🔍 Salesforce Org Explorer")
    
    # Initialize session state
    if 'org_metadata' not in st.session_state:
        st.session_state.org_metadata = None
    
    # Load button
    if st.button("🔄 Load Metadata"):
        with st.spinner("Loading..."):
            metadata = fetch_metadata(username, password, security_token, sf_mode)
            st.session_state.org_metadata = metadata
            st.success("✅ Loaded successfully")
    
    # Display if loaded
    if st.session_state.org_metadata:
        _display_metadata(st.session_state.org_metadata)

# Example 3: Field table formatting
fields = [
    {"name": "Name", "type": "string", "nillable": False},
    {"name": "Email", "type": "email", "nillable": True}
]
df = _format_field_table(fields)
st.dataframe(df)
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Metadata Storage Integrity

*For any* valid metadata structure returned by the Metadata_Fetcher, when successfully loaded, the metadata SHALL be stored in Session_State under the key "org_metadata" and SHALL be retrievable on subsequent UI reruns.

**Validates: Requirements 2.3, 8.1**

### Property 2: Metric Calculation Correctness

*For any* loaded metadata, the displayed object count SHALL equal the length of the objects list, the displayed total field count SHALL equal the sum of field counts across all objects, and the displayed relationship count SHALL equal the length of the relationships list.

**Validates: Requirements 3.1, 3.2, 3.3**

### Property 3: Object Display Completeness

*For any* loaded metadata, all objects in the metadata.objects list SHALL have a corresponding expandable section displayed in the UI.

**Validates: Requirements 4.1**

### Property 4: Expander Label Formatting

*For any* object displayed in an expander, the expander label SHALL contain both the object name and the count of fields for that object.

**Validates: Requirements 4.2**

### Property 5: Field Table Completeness

*For any* object's field list, the number of rows in the displayed Field_Table SHALL equal the number of fields in the metadata for that object.

**Validates: Requirements 5.4**

### Property 6: Nullable Icon Formatting

*For any* field displayed in the Field_Table, if the field is nullable then the Nullable column SHALL display "✓", and if the field is not nullable then the Nullable column SHALL display "✗".

**Validates: Requirements 5.5, 5.6**

### Property 7: Relationship Filtering Correctness

*For any* object name and list of relationships, the Relationship_Filter SHALL return only relationships that start with the pattern "{object_name} ->", and SHALL preserve the order of relationships from the input list.

**Validates: Requirements 6.2**

### Property 8: Error State Integrity

*For any* error that occurs during metadata loading, the Org_Explorer SHALL not update Session_State with invalid data, and SHALL preserve any previously loaded valid metadata that existed in Session_State before the error.

**Validates: Requirements 7.3, 7.4**

### Property 9: Metadata Structure Integrity

*For any* metadata received from Metadata_Fetcher, all objects in the metadata.objects list SHALL have a corresponding entry in the metadata.fields dictionary.

**Validates: Requirements 9.4**

### Property 10: Field Structure Completeness

*For any* field in any object's field list within the metadata, the field SHALL have "name", "type", and "nillable" properties.

**Validates: Requirements 9.5**

### Property 11: Credential Non-Persistence

*For any* operation in the Org_Explorer, credentials SHALL never be stored in Session_State and SHALL never be stored in the metadata structure.

**Validates: Requirements 12.1, 12.2**

### Property 12: Error Message Credential Safety

*For any* error that occurs during Org_Explorer operations, the displayed error message SHALL not contain any credential values (username, password, or security token).

**Validates: Requirements 12.4**

## Error Handling

### Error Scenario 1: Authentication Failure

**Condition**: Invalid credentials or security token provided
**Response**: 
- Catch exception from `fetch_metadata()`
- Display error message: "❌ Authentication failed: [error details]"
- Do not update `st.session_state.org_metadata`
**Recovery**: User corrects credentials in sidebar and clicks "Load Metadata" again

### Error Scenario 2: Network Timeout

**Condition**: Salesforce API request times out
**Response**:
- Catch timeout exception
- Display error message: "❌ Connection timeout. Please try again."
- Preserve previous metadata in session state if available
**Recovery**: User clicks "Load Metadata" to retry

### Error Scenario 3: Empty Metadata

**Condition**: Salesforce org has no accessible objects
**Response**:
- Display warning: "⚠️ No objects found. Check user permissions."
- Show empty state message
**Recovery**: User checks Salesforce permissions or switches to different org

### Error Scenario 4: Missing Security Token (Live Mode)

**Condition**: User selects live mode but doesn't provide security token
**Response**:
- Display error before attempting fetch: "❌ Security token required for live mode"
- Disable "Load Metadata" button or show validation error
**Recovery**: User enters security token in sidebar

## Testing Strategy

### Unit Testing Approach

**Test Coverage Goals**: 80%+ coverage for new functions

**Key Test Cases**:
1. **test_render_org_explorer_mode_mock**: Verify UI renders correctly with mock data
2. **test_render_org_explorer_mode_live**: Verify UI renders correctly with live connection (integration test)
3. **test_format_field_table**: Verify DataFrame formatting with various field types
4. **test_filter_relationships**: Verify relationship filtering logic
5. **test_error_handling_auth_failure**: Verify error display on auth failure
6. **test_error_handling_network_error**: Verify error display on network issues
7. **test_session_state_persistence**: Verify metadata persists across reruns
8. **test_empty_metadata_handling**: Verify graceful handling of empty metadata

**Mocking Strategy**:
- Mock `fetch_metadata()` to return controlled test data
- Mock Streamlit session state for isolated testing
- Mock Streamlit UI components to verify correct calls

### Property-Based Testing Approach

**Property Test Library**: Hypothesis (Python)

**Properties to Test**:
1. **Metadata Structure Invariant**: Generated metadata always has matching objects and fields keys
2. **Field Table Completeness**: Number of DataFrame rows always equals number of input fields
3. **Relationship Filtering Correctness**: Filtered relationships always start with object name
4. **UI Rendering Idempotence**: Rendering same metadata multiple times produces same output

**Example Property Test**:
```python
from hypothesis import given, strategies as st

@given(st.lists(st.text(min_size=1), min_size=1))
def test_field_table_row_count(field_names):
    """Property: DataFrame row count equals input field count."""
    fields = [{"name": name, "type": "string", "nillable": True} for name in field_names]
    df = _format_field_table(fields)
    assert len(df) == len(fields)
```

### Integration Testing Approach

**Integration Points**:
1. UI mode selection → render function call
2. Render function → `fetch_metadata()` call
3. Metadata display → Streamlit component rendering

**Test Scenarios**:
1. End-to-end flow: Select mode → Load metadata → Display objects → Expand object → View fields
2. Mode switching: Switch between org explorer and other modes, verify state isolation
3. Connection mode switching: Switch between mock and live mode, verify correct behavior

## Performance Considerations

**Metadata Caching**: 
- Store fetched metadata in `st.session_state.org_metadata`
- Avoid re-fetching on every rerun
- Provide "Refresh" button to manually reload

**Large Org Handling**:
- Current implementation limits to standard objects (Account, Contact, etc.)
- For orgs with many custom objects, consider pagination or search filtering
- Field display already limited to 12 fields per object in `fetch_metadata()`

**UI Responsiveness**:
- Use `st.spinner()` during metadata fetch to show loading state
- Use `st.expander()` for collapsible sections to avoid overwhelming UI
- Lazy render: Only render expanded object details when user clicks expander

**Memory Usage**:
- Metadata structure is compact (only essential field info)
- Session state cleared when user switches modes or closes browser

## Security Considerations

**Credential Handling**:
- Credentials entered in sidebar (existing pattern)
- No credentials stored in metadata or session state
- Use Streamlit's `type="password"` for sensitive inputs

**Read-Only Access**:
- Org explorer only calls read operations (describe API)
- No data modification or DML operations
- No SOQL queries that could expose sensitive data

**Error Message Safety**:
- Avoid exposing sensitive details in error messages
- Log full errors server-side, show sanitized messages to user
- Don't display credentials in error traces

**Session Isolation**:
- Each user session has isolated `st.session_state`
- Metadata not shared between users
- No persistent storage of org data

## Dependencies

**Existing Dependencies** (already in project):
- `streamlit`: UI framework
- `simple-salesforce`: Salesforce API client (for live mode)
- `pandas`: DataFrame formatting (Streamlit includes this)

**Existing Modules** (to reuse):
- `shared_tools.salesforce_tool`: Provides `fetch_metadata()` function
- `shared_tools.metadata_helper`: Provides `summarize_metadata()` function

**No New Dependencies Required**: This feature reuses all existing infrastructure
