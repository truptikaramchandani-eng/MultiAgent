# Requirements Document: Salesforce Org Explorer

## Introduction

The Salesforce Org Explorer is an interactive mode in the Streamlit UI that enables users to browse and explore their Salesforce organization's metadata. It provides a read-only, hierarchical view of objects, fields, and relationships, allowing users to understand their Salesforce org structure without performing a full requirement analysis workflow.

## Glossary

- **Org_Explorer**: The Salesforce Org Explorer UI mode component
- **Metadata_Fetcher**: The component that retrieves metadata from Salesforce API
- **UI_Renderer**: The component that displays metadata in the Streamlit interface
- **MetadataDict**: A dictionary structure containing objects, fields, and relationships
- **Session_State**: Streamlit's session state storage for persisting data across reruns
- **Field_Table**: A pandas DataFrame displaying field information
- **Relationship_Filter**: A component that filters relationships by object name

## Requirements

### Requirement 1: Mode Selection and Initialization

**User Story:** As a user, I want to select the Org Explorer mode, so that I can browse my Salesforce org metadata.

#### Acceptance Criteria

1. WHEN a user selects "Org Explorer" mode from the UI, THEN THE Org_Explorer SHALL display the org explorer interface
2. WHEN the org explorer interface is displayed, THEN THE Org_Explorer SHALL initialize session state with org_metadata set to None
3. WHEN the org explorer interface is displayed, THEN THE Org_Explorer SHALL display a "Load Metadata" button
4. WHEN the org explorer interface is displayed, THEN THE Org_Explorer SHALL display a header and description

### Requirement 2: Metadata Loading

**User Story:** As a user, I want to load my Salesforce org metadata, so that I can explore objects and fields.

#### Acceptance Criteria

1. WHEN a user clicks the "Load Metadata" button, THEN THE Org_Explorer SHALL call the Metadata_Fetcher with provided credentials
2. WHEN the Metadata_Fetcher is called, THEN THE Org_Explorer SHALL display a loading spinner with message "Loading Salesforce metadata..."
3. WHEN metadata is successfully fetched, THEN THE Org_Explorer SHALL store the metadata in Session_State
4. WHEN metadata is successfully fetched, THEN THE Org_Explorer SHALL display a success message "✅ Metadata loaded successfully"
5. WHEN the connection mode is "live", THEN THE Org_Explorer SHALL require a non-empty security token before calling Metadata_Fetcher

### Requirement 3: Metadata Display

**User Story:** As a user, I want to view summary metrics of my Salesforce org, so that I can understand the overall structure.

#### Acceptance Criteria

1. WHEN metadata is loaded, THEN THE UI_Renderer SHALL display the count of objects
2. WHEN metadata is loaded, THEN THE UI_Renderer SHALL display the total count of fields across all objects
3. WHEN metadata is loaded, THEN THE UI_Renderer SHALL display the count of relationships
4. WHEN metadata is loaded, THEN THE UI_Renderer SHALL display metrics in three columns

### Requirement 4: Object Browsing

**User Story:** As a user, I want to browse individual objects, so that I can see their fields and relationships.

#### Acceptance Criteria

1. WHEN metadata is loaded, THEN THE UI_Renderer SHALL display each object in an expandable section
2. WHEN an object is displayed, THEN THE UI_Renderer SHALL show the object name and field count in the expander label
3. WHEN a user expands an object section, THEN THE UI_Renderer SHALL display the object's fields in a table
4. WHEN a user expands an object section, THEN THE UI_Renderer SHALL display the object's relationships

### Requirement 5: Field Display

**User Story:** As a user, I want to view field details for each object, so that I can understand the object's structure.

#### Acceptance Criteria

1. WHEN displaying fields for an object, THEN THE Field_Table SHALL include a "Field Name" column
2. WHEN displaying fields for an object, THEN THE Field_Table SHALL include a "Type" column
3. WHEN displaying fields for an object, THEN THE Field_Table SHALL include a "Nullable" column with checkmark or X icon
4. WHEN displaying fields for an object, THEN THE Field_Table SHALL include all fields from the metadata for that object
5. WHEN a field is nullable, THEN THE Field_Table SHALL display "✓" in the Nullable column
6. WHEN a field is not nullable, THEN THE Field_Table SHALL display "✗" in the Nullable column

### Requirement 6: Relationship Display

**User Story:** As a user, I want to view relationships for each object, so that I can understand how objects are connected.

#### Acceptance Criteria

1. WHEN displaying an object with outgoing relationships, THEN THE UI_Renderer SHALL display a "Relationships" section
2. WHEN displaying relationships for an object, THEN THE Relationship_Filter SHALL filter relationships to show only those originating from that object
3. WHEN displaying relationships, THEN THE UI_Renderer SHALL format each relationship as a bullet point
4. WHEN an object has no outgoing relationships, THEN THE UI_Renderer SHALL display "No outgoing relationships"
5. WHEN metadata is loaded, THEN THE UI_Renderer SHALL display an "All Relationships" expandable section showing all relationships

### Requirement 7: Error Handling

**User Story:** As a user, I want to receive clear error messages when metadata loading fails, so that I can troubleshoot the issue.

#### Acceptance Criteria

1. WHEN authentication fails, THEN THE Org_Explorer SHALL display an error message with authentication failure details
2. WHEN a network timeout occurs, THEN THE Org_Explorer SHALL display an error message indicating connection timeout
3. WHEN an error occurs during metadata loading, THEN THE Org_Explorer SHALL not update the Session_State with invalid data
4. WHEN an error occurs, THEN THE Org_Explorer SHALL preserve any previously loaded metadata in Session_State
5. WHEN live mode is selected without a security token, THEN THE Org_Explorer SHALL display an error message indicating security token is required

### Requirement 8: Session State Management

**User Story:** As a user, I want my loaded metadata to persist across UI interactions, so that I don't need to reload it repeatedly.

#### Acceptance Criteria

1. WHEN metadata is successfully loaded, THEN THE Org_Explorer SHALL store the metadata in Session_State under key "org_metadata"
2. WHEN the UI reruns, THEN THE Org_Explorer SHALL retrieve metadata from Session_State if available
3. WHEN metadata is not yet loaded, THEN THE Org_Explorer SHALL display an informational message "Click 'Load Metadata' to explore your Salesforce org"
4. WHEN metadata is stored in Session_State, THEN THE Org_Explorer SHALL display the metadata without requiring a reload

### Requirement 9: Data Structure Validation

**User Story:** As a developer, I want metadata to follow a consistent structure, so that the UI can reliably display it.

#### Acceptance Criteria

1. WHEN metadata is received from Metadata_Fetcher, THEN THE metadata SHALL contain an "objects" key with a list of object names
2. WHEN metadata is received from Metadata_Fetcher, THEN THE metadata SHALL contain a "fields" key with a dictionary mapping object names to field lists
3. WHEN metadata is received from Metadata_Fetcher, THEN THE metadata SHALL contain a "relationships" key with a list of relationship strings
4. FOR ALL objects in the "objects" list, THE metadata SHALL have a corresponding entry in the "fields" dictionary
5. FOR ALL fields in the metadata, THE field SHALL have "name", "type", and "nillable" properties

### Requirement 10: Read-Only Operations

**User Story:** As a system administrator, I want the Org Explorer to be read-only, so that users cannot accidentally modify Salesforce data.

#### Acceptance Criteria

1. THE Org_Explorer SHALL only call read operations on the Salesforce API
2. THE Org_Explorer SHALL not perform any DML operations (insert, update, delete)
3. THE Org_Explorer SHALL not execute SOQL queries that modify data
4. WHEN the Metadata_Fetcher is called, THEN it SHALL only use Salesforce describe API operations

### Requirement 11: UI Responsiveness

**User Story:** As a user, I want the UI to remain responsive during metadata loading, so that I know the system is working.

#### Acceptance Criteria

1. WHEN metadata loading begins, THEN THE Org_Explorer SHALL display a loading spinner
2. WHEN metadata loading is in progress, THEN THE Org_Explorer SHALL display a status message
3. WHEN displaying many objects, THEN THE UI_Renderer SHALL use collapsible expanders to avoid overwhelming the interface
4. WHEN an object section is collapsed, THEN THE UI_Renderer SHALL not render the object's detailed fields and relationships

### Requirement 12: Credential Handling

**User Story:** As a user, I want my credentials to be handled securely, so that my Salesforce access is protected.

#### Acceptance Criteria

1. THE Org_Explorer SHALL not store credentials in Session_State
2. THE Org_Explorer SHALL not store credentials in the metadata structure
3. WHEN passing credentials to Metadata_Fetcher, THEN THE Org_Explorer SHALL use them only for the API call
4. WHEN displaying error messages, THEN THE Org_Explorer SHALL not include credentials in the error text
