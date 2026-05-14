# Implementation Plan: Unified Intelligent Chat

## Overview

This implementation plan transforms the current multi-mode Streamlit UI into a unified ChatGPT-like interface with intelligent query routing, parallel session management, and persistent chat history. The implementation follows a bottom-up approach: data models → storage → session management → routing → handlers → UI integration.

**Technology Stack**: Python, Streamlit, SQLite, existing LLM client (Ollama/Gemini)

**Key Implementation Principles**:
- Build persistence layer first to ensure data durability
- Implement routing logic before UI to enable testing
- Integrate handlers with existing agents (RAGAgent, MultiAgentPipeline)
- Add UI components last to wire everything together

## Tasks

- [ ] 1. Implement data models and database schema
  - [x] 1.1 Create core data model classes (Message, ChatSession, IntentResult, HandlerResponse)
    - Define `Message` dataclass with serialization methods (`to_dict`, `from_dict`)
    - Define `ChatSession` dataclass with `add_message` and `get_context` methods
    - Define `IntentResult` dataclass with `should_log_for_review` method
    - Define `HandlerResponse` dataclass with `format_for_display` method
    - Add type hints and validation for all fields
    - _Requirements: 3.2, 9.1-9.4, 13.1-13.5, 15.1-15.5_

  - [ ]* 1.2 Write unit tests for data model serialization
    - Test `Message.to_dict()` and `Message.from_dict()` round-trip
    - Test `ChatSession` message addition and context window retrieval
    - Test `IntentResult.should_log_for_review()` with various confidence levels
    - Test `HandlerResponse.format_for_display()` with different source types
    - _Requirements: 3.5_

  - [ ] 1.3 Create SQLite database schema and initialization
    - Create `sessions` table with indexes on `org_id` and `updated_at`
    - Create `messages` table with foreign key to `sessions` and indexes on `session_id` and `timestamp`
    - Implement `initialize_database()` function to create schema on first run
    - Add database migration support for future schema changes
    - _Requirements: 3.1-3.5_

- [ ] 2. Implement Chat History Store component
  - [ ] 2.1 Create ChatHistoryStore class with SQLite backend
    - Implement `__init__` with database connection and schema creation
    - Implement `save_session` to persist session metadata
    - Implement `save_message` to persist messages within 2 seconds
    - Implement `load_sessions` to retrieve all sessions for an organization
    - Implement `load_messages` to retrieve all messages for a session
    - Implement `delete_session` to remove session and associated messages
    - Implement `cleanup_old_sessions` to delete sessions older than 30 days
    - _Requirements: 3.1-3.5, 12.3-12.4_

  - [ ]* 2.2 Write unit tests for ChatHistoryStore
    - Test session creation and retrieval
    - Test message persistence and loading
    - Test session deletion cascades to messages
    - Test cleanup of old sessions
    - Test database connection error handling
    - _Requirements: 3.1-3.5_

  - [ ]* 2.3 Write integration tests for persistence round-trip
    - Test creating session, adding messages, reloading from disk
    - Test multiple sessions with independent message histories
    - Test database file creation and permissions
    - _Requirements: 3.5_

- [ ] 3. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 4. Implement Session Manager component
  - [ ] 4.1 Create SessionManager class with in-memory session management
    - Implement `create_session` to generate UUID-based sessions
    - Implement `get_session` to retrieve session by ID
    - Implement `add_message` to append messages to session history
    - Implement `generate_title` to create descriptive titles from first message (50 char limit)
    - Implement `delete_session` to remove from memory and call ChatHistoryStore
    - Implement `get_context` to return most recent 20 messages
    - Integrate with ChatHistoryStore for persistence on every message addition
    - _Requirements: 2.1-2.5, 4.1-4.4, 14.1-14.4_

  - [ ]* 4.2 Write unit tests for SessionManager
    - Test session creation generates valid UUIDs
    - Test message addition updates session timestamp
    - Test title generation truncates at 50 characters
    - Test context window returns exactly 20 most recent messages
    - Test session deletion removes from memory
    - _Requirements: 2.1-2.5, 4.1-4.4_

  - [ ]* 4.3 Write integration tests for session persistence
    - Test SessionManager persists messages to ChatHistoryStore
    - Test loading sessions on SessionManager initialization
    - Test session switching maintains independent context
    - _Requirements: 2.3, 14.1-14.2_

- [ ] 5. Implement Query Router component
  - [ ] 5.1 Create QueryRouter class with intent classification
    - Define `INTENT_PATTERNS` dictionary with keywords and confidence thresholds
    - Implement `classify_intent` using keyword matching
    - Calculate confidence scores based on keyword matches
    - Return `IntentResult` with intent, confidence, matched keywords, and processing time
    - Log queries with confidence below 0.7 for manual review
    - Ensure classification completes within 100ms
    - _Requirements: 5.1, 6.1, 7.1, 8.1, 9.1-9.4_

  - [ ]* 5.2 Write unit tests for intent classification
    - Test Salesforce org intent detection with keywords ["list objects", "show objects", "custom objects"]
    - Test requirement analysis intent with keywords ["create", "build", "LWC", "Apex"]
    - Test knowledge base intent with keywords ["what is", "how to", "explain"]
    - Test general Q&A fallback for unmatched queries
    - Test confidence scoring accuracy
    - Test classification performance (< 100ms)
    - _Requirements: 5.1, 6.1, 7.1, 8.1, 9.1-9.4_

  - [ ] 5.3 Implement query routing to handlers
    - Implement `route_query` to dispatch to appropriate handler based on intent
    - Handle handler exceptions and convert to `ErrorResponse`
    - Add timeout handling for handlers (5s for Salesforce, 60s for requirement analysis, 10s for others)
    - _Requirements: 5.1-5.5, 6.1-6.5, 7.1-7.5, 8.1-8.4_

- [ ] 6. Implement intent handlers
  - [ ] 6.1 Create SalesforceMetadataHandler
    - Implement `handle` method to fetch Salesforce org metadata
    - Format response as readable list of objects, fields, and relationships
    - Add source attribution "Source: Connected Salesforce Org"
    - Handle connection errors with user-friendly messages and "Reconnect" suggestion
    - Ensure response within 5 seconds
    - _Requirements: 5.1-5.5, 15.2_

  - [ ] 6.2 Create RequirementAnalysisHandler
    - Implement `handle` method to execute BA → FC → TA agent pipeline
    - Integrate with existing `MultiAgentPipeline` from current codebase
    - Add progress indicators for each agent stage
    - Format response with business requirements, functional requirements, and solution design
    - Add source attribution "Source: Multi-Agent Analysis Pipeline"
    - Ensure completion within 60 seconds
    - _Requirements: 6.1-6.5, 15.3_

  - [ ] 6.3 Create KnowledgeBaseHandler
    - Implement `handle` method to query RAG knowledge base
    - Integrate with existing `RAGAgent` from current codebase
    - Return answer with top 3 source documents and similarity scores
    - Handle low confidence (< 0.3) with "No relevant information found" message
    - Add source attribution "Source: RAG Knowledge Base"
    - _Requirements: 7.1-7.5, 15.1_

  - [ ] 6.4 Create GeneralQAHandler
    - Implement `handle` method using existing `llm_client`
    - Process query without accessing Salesforce or knowledge base
    - Ensure response within 10 seconds
    - Add source attribution "Source: LLM"
    - _Requirements: 8.1-8.4_

  - [ ]* 6.5 Write unit tests for handlers
    - Test each handler with representative queries
    - Test error handling and timeout scenarios
    - Test source attribution formatting
    - Mock external dependencies (Salesforce API, RAG system, LLM)
    - _Requirements: 5.1-8.4_

- [ ] 7. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Implement error handling system
  - [ ] 8.1 Create ErrorResponse dataclass and error handling utilities
    - Define `ErrorResponse` dataclass with error_type, message, suggested_actions, technical_details
    - Implement `handle_error` function to map exceptions to user-friendly responses
    - Define error mappings for `SalesforceConnectionError`, `HandlerTimeoutError`, `StorageError`
    - Add logging for all errors with timestamps and session IDs
    - _Requirements: 13.1-13.5_

  - [ ]* 8.2 Write unit tests for error handling
    - Test error response formatting for each error type
    - Test suggested actions are appropriate for error category
    - Test error logging includes required metadata
    - _Requirements: 13.1-13.5_

- [ ] 9. Implement Chat Interface UI component
  - [ ] 9.1 Create ChatInterface class with Streamlit rendering
    - Implement `render` method to display complete interface
    - Implement `render_sidebar` to show session list and "New Chat" button
    - Implement `render_chat_area` to display messages for current session
    - Add visual distinction between user and assistant messages
    - Add message timestamps
    - Use Streamlit session state to manage `current_session_id` and `sessions`
    - _Requirements: 1.1-1.6_

  - [ ] 9.2 Implement user input handling and query processing
    - Implement `handle_user_input` to process queries through QueryRouter
    - Add typing indicator during processing
    - Integrate with SessionManager to add messages to current session
    - Display handler responses in chat area
    - _Requirements: 1.1-1.6, 10.1-10.4_

  - [ ] 9.3 Implement streaming response display
    - Implement `stream_response` using Streamlit's streaming capabilities
    - Display typing indicator while waiting for first token
    - Update display at least every 500ms during streaming
    - Remove typing indicator when streaming completes
    - _Requirements: 10.1-10.4_

  - [ ] 9.4 Add message action controls (Copy, Regenerate)
    - Add "Copy" button for each assistant message
    - Implement clipboard copy functionality
    - Display "Copied!" confirmation for 2 seconds
    - Add "Regenerate" button for most recent assistant message
    - Implement regeneration by resubmitting previous user query
    - _Requirements: 11.1-11.5_

  - [ ] 9.5 Implement session management UI controls
    - Add "New Chat" button in sidebar
    - Implement session creation on button click
    - Add delete button for each session in sidebar
    - Implement deletion confirmation dialog "Delete this chat? This cannot be undone."
    - Remove deleted session from sidebar within 500ms
    - Implement session switching with history loading within 500ms
    - _Requirements: 2.1-2.5, 12.1-12.5_

  - [ ] 9.6 Add source attribution display
    - Display source information below each assistant message
    - Format sources as "Source: [handler name]"
    - For knowledge base responses, show top 3 source documents with similarity scores
    - Make source references expandable to show full details
    - _Requirements: 15.1-15.5_

- [ ] 10. Integration and wiring
  - [ ] 10.1 Wire all components together in main application
    - Initialize ChatHistoryStore with database path from config
    - Initialize SessionManager with ChatHistoryStore
    - Initialize QueryRouter with all handlers
    - Initialize ChatInterface with SessionManager and QueryRouter
    - Load existing sessions on application startup
    - _Requirements: All_

  - [ ] 10.2 Create configuration file
    - Define `CHAT_CONFIG` with database path, session limits, retention days, timeouts
    - Add configuration for intent confidence thresholds
    - Add configuration for context window size
    - _Requirements: 2.4, 3.4, 9.2, 14.3_

  - [ ] 10.3 Add database initialization on first run
    - Check if database file exists
    - Create schema and indexes if not exists
    - Run cleanup of old sessions on startup
    - _Requirements: 3.1-3.5_

  - [ ]* 10.4 Write end-to-end integration tests
    - Test complete flow: user input → routing → handler → response → persistence
    - Test session switching maintains independent context
    - Test chat history survives application restart
    - Test all four intent types with representative queries
    - Test error handling displays user-friendly messages
    - _Requirements: All_

- [ ] 11. Add new route and migration strategy
  - [ ] 11.1 Create new `/unified-chat` route in Streamlit app
    - Add route alongside existing UI
    - Make unified chat accessible for testing
    - Keep existing UI at original routes
    - _Requirements: 1.1-1.6_

  - [ ] 11.2 Add navigation between legacy and unified UI
    - Add link to unified chat from legacy UI
    - Add link to legacy UI from unified chat (for transition period)
    - Document migration plan in README
    - _Requirements: 1.1-1.6_

- [ ] 12. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- The implementation builds from data layer → business logic → UI for testability
- Existing agents (RAGAgent, MultiAgentPipeline) are wrapped in handler interfaces to preserve functionality
- Migration strategy allows parallel operation of old and new UI during transition
