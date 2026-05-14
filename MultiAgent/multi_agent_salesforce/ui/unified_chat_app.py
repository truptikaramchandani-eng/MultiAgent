"""Unified Intelligent Chat - New Route.

This module provides the new /unified-chat route that can run alongside
the existing UI during the transition period.

**Validates: Requirements 1.1-1.6**
"""

import streamlit as st
from chat.app import run_app


def main():
    """Main entry point for unified chat."""
    st.set_page_config(
        page_title="Unified Intelligent Chat",
        page_icon="💬",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Run unified chat app
    run_app(org_id="default", sf_mode="mock")


if __name__ == "__main__":
    main()
