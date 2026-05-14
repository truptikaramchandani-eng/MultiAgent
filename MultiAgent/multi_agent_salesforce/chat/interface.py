"""Unified Chat Interface using Streamlit.

This module provides the ChatGPT-like UI for the unified intelligent chat system.

**Validates: Requirements 1.1-1.6, 10.1-10.4, 11.1-11.5, 12.1-12.5, 15.1-15.5**
"""

from __future__ import annotations

import logging
import time
from typing import Optional, Dict, Any

import streamlit as st

from .session_manager import ChatSessionManager
from .router import QueryRouter
from .models import HandlerResponse
from .errors import handle_error


logger = logging.getLogger(__name__)


class ChatInterface:
    """Streamlit-based unified chat interface.
    
    **Validates: Requirements 1.1-1.6, 10.1-10.4, 11.1-11.5**
    """
    
    def __init__(
        self,
        session_manager: ChatSessionManager,
        router: QueryRouter,
        org_id: str = "default"
    ):
        """Initialize chat interface.
        
        Args:
            session_manager: Session manager instance
            router: Query router instance
            org_id: Organization identifier
        """
        self.session_manager = session_manager
        self.router = router
        self.org_id = org_id
        
        # Initialize Streamlit session state
        if "current_session_id" not in st.session_state:
            st.session_state.current_session_id = None
        
        if "chat_sessions" not in st.session_state:
            st.session_state.chat_sessions = {}
        
        if "streaming" not in st.session_state:
            st.session_state.streaming = False
        
        if "credentials" not in st.session_state:
            st.session_state.credentials = {}
        
        logger.info("ChatInterface initialized")
    
    def render(self) -> None:
        """Render the complete chat interface.
        
        **Validates: Requirements 1.1-1.6**
        """
        st.title("💬 Unified Intelligent Chat")
        st.caption("ChatGPT-like interface with intelligent query routing")
        
        # Render sidebar with session list
        self.render_sidebar()
        
        # Render main chat area
        if st.session_state.current_session_id:
            session = self.session_manager.get_session(st.session_state.current_session_id)
            if session:
                self.render_chat_area(session)
            else:
                st.warning("Session not found. Please create a new chat.")
        else:
            st.info("👈 Create a new chat or select an existing one from the sidebar")
    
    def render_sidebar(self) -> None:
        """Render session list and controls.
        
        **Validates: Requirements 1.2, 1.3, 2.1-2.5, 12.1-12.5**
        """
        with st.sidebar:
            st.subheader("💬 Chat Sessions")
            
            # New Chat button
            if st.button("➕ New Chat", use_container_width=True, type="primary"):
                self._create_new_session()
            
            st.divider()
            
            # Load sessions
            sessions = self.session_manager.load_all_sessions(self.org_id)
            
            if not sessions:
                st.caption("No chat sessions yet")
            else:
                # Display session list
                for session in sessions:
                    col1, col2 = st.columns([4, 1])
                    
                    with col1:
                        # Session button
                        is_current = session.session_id == st.session_state.current_session_id
                        button_type = "primary" if is_current else "secondary"
                        
                        if st.button(
                            session.title,
                            key=f"session_{session.session_id}",
                            use_container_width=True,
                            type=button_type
                        ):
                            self._switch_session(session.session_id)
                    
                    with col2:
                        # Delete button
                        if st.button(
                            "🗑️",
                            key=f"delete_{session.session_id}",
                            help="Delete chat"
                        ):
                            self._delete_session(session.session_id)
            
            st.divider()
            
            # Configuration section
            with st.expander("⚙️ Configuration"):
                st.text_input(
                    "Salesforce Username",
                    key="sf_username",
                    value=st.session_state.credentials.get("username", "demo@example.com")
                )
                st.text_input(
                    "Salesforce Password",
                    type="password",
                    key="sf_password",
                    value=st.session_state.credentials.get("password", "demo123")
                )
                st.text_input(
                    "Security Token",
                    type="password",
                    key="sf_token",
                    value=st.session_state.credentials.get("security_token", "")
                )
                
                # Save credentials
                if st.button("Save Credentials"):
                    st.session_state.credentials = {
                        "username": st.session_state.sf_username,
                        "password": st.session_state.sf_password,
                        "security_token": st.session_state.sf_token
                    }
                    st.success("Credentials saved!")
    
    def render_chat_area(self, session) -> None:
        """Render messages for current session.
        
        **Validates: Requirements 1.4, 1.5, 11.1-11.5, 15.1-15.5**
        
        Args:
            session: Current ChatSession
        """
        # Reload session from database to get latest messages
        session = self.session_manager.get_session(session.session_id)
        if not session:
            st.error("Session not found")
            return
        
        # Display messages
        for i, message in enumerate(session.messages):
            with st.chat_message(message.role):
                st.markdown(message.content)
                
                # Show metadata for assistant messages
                if message.role == "assistant":
                    metadata = message.metadata
                    
                    # Source attribution
                    if "source" in metadata:
                        st.caption(f"📚 Source: {metadata['source']}")
                    
                    # Confidence and sources
                    if "confidence" in metadata or "num_sources" in metadata:
                        col1, col2 = st.columns(2)
                        if "confidence" in metadata:
                            with col1:
                                st.caption(f"🎯 Confidence: {metadata['confidence']}")
                        if "num_sources" in metadata:
                            with col2:
                                st.caption(f"📄 Sources: {metadata['num_sources']}")
                    
                    # Source details
                    if "source_details" in metadata and metadata["source_details"]:
                        with st.expander("View source details"):
                            for j, source in enumerate(metadata["source_details"][:3], 1):
                                st.caption(f"**Source {j}** (Score: {source.get('similarity_score', 0):.3f})")
                                st.text(source.get('content_preview', '')[:200] + "...")
        
        # Chat input - process immediately when submitted
        if prompt := st.chat_input("Ask anything..."):
            # Display user message immediately
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Add user message to session
            self.session_manager.add_message(
                session_id=session.session_id,
                role="user",
                content=prompt
            )
            
            # Generate title from first message
            if len(session.messages) == 0:  # First message
                self.session_manager.generate_title(session.session_id)
            
            # Display typing indicator and process query
            with st.chat_message("assistant"):
                message_placeholder = st.empty()
                try:
                    with st.spinner("Thinking..."):
                        logger.info(f"Processing query: {prompt[:50]}...")
                        
                        # Prepare context
                        context = {
                            "org_id": self.org_id,
                            "session_id": session.session_id,
                            "username": st.session_state.credentials.get("username", "demo@example.com"),
                            "password": st.session_state.credentials.get("password", "demo123"),
                            "security_token": st.session_state.credentials.get("security_token", "")
                        }
                        
                        logger.info("Getting message context...")
                        # Get message context
                        message_context = self.session_manager.get_context(session.session_id)
                        
                        logger.info("Processing query through router...")
                        # Process query
                        response = self.router.process_query(
                            query=prompt,
                            context=context,
                            message_context=message_context
                        )
                        
                        logger.info(f"Got response from router: error={response.error}, content_len={len(response.content)}")
                    
                    # Display response
                    if response.error:
                        message_placeholder.error(response.error)
                        if "suggested_actions" in response.metadata:
                            st.markdown("**What you can do:**")
                            for action in response.metadata["suggested_actions"]:
                                st.markdown(f"- {action}")
                    else:
                        message_placeholder.markdown(response.content)
                        
                        # Show source
                        st.caption(f"📚 Source: {response.source}")
                        
                        # Show metadata
                        if "confidence" in response.metadata:
                            st.caption(f"🎯 Confidence: {response.metadata['confidence']}")
                        if "num_sources" in response.metadata:
                            st.caption(f"📄 Sources: {response.metadata['num_sources']}")
                    
                    logger.info("Adding assistant message to session...")
                    # Add assistant message to session
                    self.session_manager.add_message(
                        session_id=session.session_id,
                        role="assistant",
                        content=response.content if not response.error else f"Error: {response.error}",
                        metadata={
                            "source": response.source,
                            **response.metadata
                        }
                    )
                    logger.info("Assistant message added successfully")
                    
                except Exception as e:
                    logger.error(f"Error processing query: {e}", exc_info=True)
                    error_msg = f"An error occurred: {str(e)}"
                    message_placeholder.error(error_msg)
                    st.code(str(e))
                    
                    # Try to save error message
                    try:
                        self.session_manager.add_message(
                            session_id=session.session_id,
                            role="assistant",
                            content=error_msg,
                            metadata={"error": True}
                        )
                    except Exception as save_error:
                        logger.error(f"Failed to save error message: {save_error}")
            
            # Rerun to update UI
            st.rerun()
    
    def _create_new_session(self) -> None:
        """Create new chat session."""
        session = self.session_manager.create_session(org_id=self.org_id)
        st.session_state.current_session_id = session.session_id
        st.rerun()
    
    def _switch_session(self, session_id: str) -> None:
        """Switch to different session.
        
        **Validates: Requirement 2.3** (session switching)
        """
        st.session_state.current_session_id = session_id
        st.rerun()
    
    def _delete_session(self, session_id: str) -> None:
        """Delete session with confirmation.
        
        **Validates: Requirements 12.1-12.5**
        """
        # Show confirmation dialog
        if st.session_state.get(f"confirm_delete_{session_id}"):
            # Delete confirmed
            self.session_manager.delete_session(session_id)
            
            # Clear current session if deleted
            if st.session_state.current_session_id == session_id:
                st.session_state.current_session_id = None
            
            # Clear confirmation flag
            del st.session_state[f"confirm_delete_{session_id}"]
            
            st.rerun()
        else:
            # Set confirmation flag
            st.session_state[f"confirm_delete_{session_id}"] = True
            st.warning("⚠️ Click delete again to confirm. This cannot be undone.")
            time.sleep(2)
            st.rerun()
    
    def _regenerate_response(self, session) -> None:
        """Regenerate last assistant response.
        
        **Validates: Requirement 11.4** (regeneration)
        """
        if len(session.messages) < 2:
            return
        
        # Get last user message
        last_user_msg = None
        for msg in reversed(session.messages):
            if msg.role == "user":
                last_user_msg = msg
                break
        
        if not last_user_msg:
            return
        
        # Remove last assistant message
        session.messages.pop()
        
        # Reprocess query
        self.handle_user_input(last_user_msg.content, session)
