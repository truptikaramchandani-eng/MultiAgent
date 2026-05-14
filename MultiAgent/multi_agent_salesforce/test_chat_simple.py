"""Simple test to verify chat functionality."""
import streamlit as st
from chat.app import create_app

st.set_page_config(page_title="Test Chat", layout="wide")

# Initialize app
if "app" not in st.session_state:
    st.session_state.app = create_app(org_id="default", sf_mode="mock")
    st.session_state.current_session_id = None

app = st.session_state.app

st.title("Test Chat")

# Sidebar
with st.sidebar:
    if st.button("New Chat"):
        session = app.session_manager.create_session(org_id="default")
        st.session_state.current_session_id = session.session_id
        st.rerun()
    
    sessions = app.session_manager.load_all_sessions("default")
    for session in sessions:
        if st.button(session.title, key=f"sess_{session.session_id}"):
            st.session_state.current_session_id = session.session_id
            st.rerun()

# Main area
if st.session_state.current_session_id:
    session = app.session_manager.get_session(st.session_state.current_session_id)
    
    if session:
        # Display messages
        for msg in session.messages:
            with st.chat_message(msg.role):
                st.write(msg.content)
        
        # Chat input
        if prompt := st.chat_input("Type a message..."):
            # Add user message
            with st.chat_message("user"):
                st.write(prompt)
            
            app.session_manager.add_message(
                session_id=session.session_id,
                role="user",
                content=prompt
            )
            
            # Process and add assistant response
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        context = {
                            "org_id": "default",
                            "session_id": session.session_id,
                            "username": "demo@example.com",
                            "password": "demo123",
                            "security_token": ""
                        }
                        
                        response = app.router.process_query(
                            query=prompt,
                            context=context,
                            message_context=[]
                        )
                        
                        st.write(response.content if not response.error else f"Error: {response.error}")
                        
                        app.session_manager.add_message(
                            session_id=session.session_id,
                            role="assistant",
                            content=response.content if not response.error else f"Error: {response.error}",
                            metadata={"source": response.source}
                        )
                    except Exception as e:
                        st.error(f"Error: {e}")
                        import traceback
                        st.code(traceback.format_exc())
            
            st.rerun()
else:
    st.info("Create a new chat to get started")
