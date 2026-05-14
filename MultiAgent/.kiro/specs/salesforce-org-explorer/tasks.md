# Implementation Plan: Salesforce Org Explorer

## Overview

This implementation adds a new "Org Explorer" mode to the Streamlit UI that allows users to browse and explore their Salesforce organization's metadata. The feature reuses the existing `fetch_metadata()` function from `shared_tools/salesforce_tool.py` and integrates seamlessly with the current UI architecture in `ui/rag_app.py`.

## Tasks

- [ ] 1. Create helper functions for metadata formatting
  - [x] 1.1 Implement `_format_field_table()` function
    - Create function that converts field list to pandas DataFrame
    - Include columns: "Field Name", "Type", "Nullable"
    - Format nullable column with "✓" for True and "✗" for False
    - _Requirements: 5.1, 5.2, 5.3, 5.5, 5.6_
  
  - [ ]* 1.2 Write property test for field table formatting
    - **Property 5: Field Table Completeness**
    - **Validates: Requirements 5.4**
    - Test that number of DataFrame rows equals number of input fields
  
  - [ ] 1.3 Implement `_filter_relationships()` function
    - Create function that filters relationships by object name
    - Return only relationships starting with "{object_name} ->"
    - Preserve order of relationships from input list
    - _Requirements: 6.2_
  
  - [ ]* 1.4 Write property test for relationship filtering
    - **Property 7: Relationship Filtering Correctness**
    - **Validates: Requirements 6.2**
    - Test that filtered relationships start with correct pattern and preserve order

- [ ] 2. Implement object details display function
  - [ ] 2.1 Create `_display_object_details()` function
    - Accept object_name, fields list, and all_relationships as parameters
    - Display "📋 Fields" subheader
    - Call `_format_field_table()` to create DataFrame and display it
    - Filter relationships using `_filter_relationships()`
    - Display "🔗 Relationships" subheader if relationships exist
    - Display "No outgoing relationships" caption if no relationships
    - _Requirements: 4.3, 5.1, 5.2, 5.3, 6.1, 6.3, 6.4_
  
  - [ ]* 2.2 Write unit tests for object details display
    - Test with object that has relationships
    - Test with object that has no relationships
    - Test field table rendering
    - _Requirements: 4.3, 6.1, 6.4_

- [ ] 3. Implement metadata display function
  - [ ] 3.1 Create `_display_metadata()` function
    - Accept metadata dictionary as parameter
    - Create three columns for metrics display
    - Display object count, total field count, and relationship count
    - Add divider after metrics
    - Loop through objects and create expanders with format "{object_name} ({field_count} fields)"
    - Call `_display_object_details()` within each expander
    - Create "All Relationships" expander at the end
    - Display all relationships as bullet points
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 6.5_
  
  - [ ]* 3.2 Write property test for metric calculation
    - **Property 2: Metric Calculation Correctness**
    - **Validates: Requirements 3.1, 3.2, 3.3**
    - Test that displayed counts match actual metadata structure
  
  - [ ]* 3.3 Write property test for object display completeness
    - **Property 3: Object Display Completeness**
    - **Validates: Requirements 4.1**
    - Test that all objects in metadata have corresponding expanders

- [ ] 4. Checkpoint - Ensure helper functions work correctly
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Implement main org explorer rendering function
  - [ ] 5.1 Create `render_org_explorer_mode()` function
    - Accept username, password, security_token, and sf_mode as parameters
    - Display header "🔍 Salesforce Org Explorer"
    - Display description "Browse your Salesforce org metadata"
    - Initialize session state with 'org_metadata' set to None if not exists
    - Create "🔄 Load Metadata" button
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 8.1, 8.2_
  
  - [ ] 5.2 Implement metadata loading logic
    - Check that username and password are not empty
    - If sf_mode is "live", check that security_token is not empty
    - Display error if credentials are missing
    - Wrap fetch_metadata() call in try-except block
    - Display spinner with message "Loading Salesforce metadata..."
    - Store metadata in st.session_state.org_metadata on success
    - Display success message "✅ Metadata loaded successfully"
    - Display error message on failure without exposing credentials
    - Preserve previous metadata in session state on error
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 7.1, 7.2, 7.3, 7.4, 7.5, 12.4_
  
  - [ ] 5.3 Implement metadata display logic
    - Check if st.session_state.org_metadata is not None
    - If metadata exists, call `_display_metadata()`
    - If metadata is None, display info message "Click 'Load Metadata' to explore your Salesforce org"
    - _Requirements: 8.3, 8.4_
  
  - [ ]* 5.4 Write property test for metadata storage integrity
    - **Property 1: Metadata Storage Integrity**
    - **Validates: Requirements 2.3, 8.1**
    - Test that valid metadata is stored and retrievable from session state
  
  - [ ]* 5.5 Write property test for error state integrity
    - **Property 8: Error State Integrity**
    - **Validates: Requirements 7.3, 7.4**
    - Test that errors don't corrupt session state and preserve previous metadata

- [ ] 6. Integrate org explorer mode into main UI
  - [ ] 6.1 Add "🔍 Salesforce Org Explorer" to mode selection in `run_ui()`
    - Import `render_org_explorer_mode` function
    - Add "🔍 Salesforce Org Explorer" option to mode_tab radio button
    - Add conditional branch to call `render_org_explorer_mode()` when mode is selected
    - Pass username, password, security_token, and sf_mode parameters
    - _Requirements: 1.1_
  
  - [ ]* 6.2 Write integration test for mode selection
    - Test that selecting org explorer mode renders the correct interface
    - Test that mode switching preserves session state
    - _Requirements: 1.1_

- [ ] 7. Add data structure validation
  - [ ]* 7.1 Write property test for metadata structure integrity
    - **Property 9: Metadata Structure Integrity**
    - **Validates: Requirements 9.4**
    - Test that all objects in metadata.objects have corresponding entries in metadata.fields
  
  - [ ]* 7.2 Write property test for field structure completeness
    - **Property 10: Field Structure Completeness**
    - **Validates: Requirements 9.5**
    - Test that all fields have required properties: name, type, nillable

- [ ] 8. Add security validation tests
  - [ ]* 8.1 Write property test for credential non-persistence
    - **Property 11: Credential Non-Persistence**
    - **Validates: Requirements 12.1, 12.2**
    - Test that credentials are never stored in session state or metadata
  
  - [ ]* 8.2 Write property test for error message credential safety
    - **Property 12: Error Message Credential Safety**
    - **Validates: Requirements 12.4**
    - Test that error messages don't contain credential values

- [ ] 9. Final checkpoint - End-to-end testing
  - Ensure all tests pass, ask the user if questions arise.
  - Test complete workflow: mode selection → load metadata → browse objects → view fields and relationships
  - Test error scenarios: missing credentials, authentication failure, network timeout
  - Verify session state persistence across UI reruns

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- The implementation reuses existing `fetch_metadata()` from `shared_tools/salesforce_tool.py`
- All new code should be added to `ui/rag_app.py` or new helper modules in the `ui/` directory
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- Integration tests ensure proper interaction between UI components
- All credential handling must follow security requirements (no storage, no exposure in errors)
