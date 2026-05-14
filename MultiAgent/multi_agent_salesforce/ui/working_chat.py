"""Working Unified Intelligent Chat Interface.

A simplified, working implementation of the chat interface.
"""

import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from chat.storage import ChatHistoryStore
from chat.session_manager import ChatSessionManager
from chat.router import QueryRouter
from chat.handlers import (
    SalesforceMetadataHandler,
    RequirementAnalysisHandler,
    KnowledgeBaseHandler,
    GeneralQAHandler
)

# Page config
st.set_page_config(
    page_title="Unified Intelligent Chat",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize components (only once)
@st.cache_resource
def init_app():
    """Initialize app components."""
    storage = ChatHistoryStore(db_path="data/chat_history.db")
    session_manager = ChatSessionManager(storage=storage)
    
    handlers = {
        "salesforce_org": SalesforceMetadataHandler(sf_mode="mock"),
        "requirement_analysis": RequirementAnalysisHandler(sf_mode="mock"),
        "knowledge_base": KnowledgeBaseHandler(),
        "general_qa": GeneralQAHandler()
    }
    
    router = QueryRouter(handlers=handlers)
    
    return session_manager, router

session_manager, router = init_app()

# Initialize session state
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = None

if "credentials" not in st.session_state:
    st.session_state.credentials = {
        "username": "demo@example.com",
        "password": "demo123",
        "security_token": "",
        "mode": "mock",
        "org_type": "production"
    }

# Title
st.title("💬 Unified Intelligent Chat")
st.caption("ChatGPT-like interface with intelligent query routing")

# Show connection mode badge
mode = st.session_state.credentials.get("mode", "mock")
if mode == "mock":
    st.info("🧪 **Mock Mode** - Using simulated Salesforce data for testing")
else:
    st.success("🔴 **Live Mode** - Connected to real Salesforce")

# Sidebar
with st.sidebar:
    st.subheader("💬 Chat Sessions")
    
    # New Chat button
    if st.button("➕ New Chat", use_container_width=True, type="primary"):
        session = session_manager.create_session(org_id="default")
        st.session_state.current_session_id = session.session_id
        st.rerun()
    
    st.divider()
    
    # Load and display sessions
    sessions = session_manager.load_all_sessions("default")
    
    if not sessions:
        st.caption("No chat sessions yet")
    else:
        for session in sessions:
            col1, col2 = st.columns([4, 1])
            
            with col1:
                is_current = session.session_id == st.session_state.current_session_id
                button_type = "primary" if is_current else "secondary"
                
                if st.button(
                    session.title,
                    key=f"session_{session.session_id}",
                    use_container_width=True,
                    type=button_type
                ):
                    st.session_state.current_session_id = session.session_id
                    st.rerun()
            
            with col2:
                if st.button("🗑️", key=f"delete_{session.session_id}", help="Delete"):
                    session_manager.delete_session(session.session_id)
                    if st.session_state.current_session_id == session.session_id:
                        st.session_state.current_session_id = None
                    st.rerun()
    
    st.divider()
    
    # Configuration
    with st.expander("⚙️ Configuration", expanded=False):
        # Mode selector at the top
        mode = st.selectbox(
            "Connection Mode",
            options=["mock", "live"],
            index=0,
            help="Mock mode for testing (validates format only), Live mode for real Salesforce"
        )
        st.session_state.credentials["mode"] = mode
        
        # Org Type selector
        org_type = st.selectbox(
            "Org Type",
            options=["production", "sandbox"],
            index=0,
            help="Production org (login.salesforce.com) or Sandbox org (test.salesforce.com)"
        )
        st.session_state.credentials["org_type"] = org_type
        
        # Show mode-specific warning
        if mode == "mock":
            st.info(f"🧪 **Mock Mode**: Simulating {org_type} org. Credentials are validated for format only. No actual Salesforce connection is made.")
        else:
            org_url = "test.salesforce.com" if org_type == "sandbox" else "login.salesforce.com"
            st.warning(f"🔴 **Live Mode**: Will connect to {org_type} org at {org_url}. Ensure credentials are correct.")
        
        st.divider()
        
        st.session_state.credentials["username"] = st.text_input(
            "Salesforce Username",
            value=st.session_state.credentials["username"],
            help="Must be a valid email address (e.g., user@example.com)"
        )
        st.session_state.credentials["password"] = st.text_input(
            "Salesforce Password",
            type="password",
            value=st.session_state.credentials["password"],
            help="Minimum 8 characters"
        )
        st.session_state.credentials["security_token"] = st.text_input(
            "Security Token",
            type="password",
            value=st.session_state.credentials["security_token"],
            help="Required for live mode only"
        )
        
        st.divider()
        
        # Test Connection button
        if st.button("🔌 Test Connection", use_container_width=True, type="primary"):
            with st.spinner("Testing connection..."):
                # Force reload to get latest validation code
                import importlib
                import shared_tools.salesforce_tool
                import shared_tools.tools_impl
                importlib.reload(shared_tools.salesforce_tool)
                importlib.reload(shared_tools.tools_impl)
                from shared_tools.tools_impl import validate_salesforce_connection
                
                # Debug: Show what we're testing
                st.caption(f"Testing: {st.session_state.credentials['username']} (mode: {mode}, org: {org_type})")
                
                result = validate_salesforce_connection(
                    username=st.session_state.credentials["username"],
                    password=st.session_state.credentials["password"],
                    security_token=st.session_state.credentials["security_token"],
                    mode=mode,
                    org_type=org_type
                )
                
                # Debug: Show full result
                with st.expander("Debug Info", expanded=False):
                    st.json(result)
                
                if result["status"] == "success" and result["connected"]:
                    st.success(f"✅ {result['message']}")
                else:
                    st.error(f"❌ {result.get('message', 'Connection failed')}")

# Main chat area
if st.session_state.current_session_id:
    # Load session with messages
    session = session_manager.get_session(st.session_state.current_session_id)
    
    if not session:
        st.error("Session not found")
    else:
        # Display all messages
        for msg in session.messages:
            with st.chat_message(msg.role):
                st.markdown(msg.content)
                
                # Show metadata for assistant messages
                if msg.role == "assistant" and msg.metadata:
                    if "source" in msg.metadata:
                        st.caption(f"📚 Source: {msg.metadata['source']}")
        
        # Chat input
        if prompt := st.chat_input("Ask anything..."):
            # Add user message
            session_manager.add_message(
                session_id=session.session_id,
                role="user",
                content=prompt
            )
            
            # Generate title from first message
            if len(session.messages) == 0:
                session_manager.generate_title(session.session_id)
            
            # Process query
            try:
                context = {
                    "org_id": "default",
                    "session_id": session.session_id,
                    "username": st.session_state.credentials["username"],
                    "password": st.session_state.credentials["password"],
                    "security_token": st.session_state.credentials["security_token"],
                    "mode": st.session_state.credentials.get("mode", "mock"),
                    "org_type": st.session_state.credentials.get("org_type", "production")
                }
                
                with st.spinner("Thinking..."):
                    response = router.process_query(
                        query=prompt,
                        context=context,
                        message_context=[]
                    )
                
                # Add assistant response
                session_manager.add_message(
                    session_id=session.session_id,
                    role="assistant",
                    content=response.content if not response.error else f"Error: {response.error}",
                    metadata={
                        "source": response.source,
                        **response.metadata
                    }
                )
                
                # Clear the session from cache to force reload
                if session.session_id in session_manager.sessions:
                    del session_manager.sessions[session.session_id]
                
                # Rerun to display the new messages
                st.rerun()
                
            except Exception as e:
                st.error(f"Error: {e}")
                import traceback
                st.code(traceback.format_exc())
                
                # Save error message
                session_manager.add_message(
                    session_id=session.session_id,
                    role="assistant",
                    content=f"Error: {str(e)}",
                    metadata={"error": True}
                )
                
                # Clear the session from cache to force reload
                if session.session_id in session_manager.sessions:
                    del session_manager.sessions[session.session_id]
                
                # Rerun to show error
                st.rerun()

else:
    st.info("👈 Create a new chat or select an existing one from the sidebar")
