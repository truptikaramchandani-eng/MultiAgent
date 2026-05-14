"""Main application for Unified Intelligent Chat.

This module wires all components together and provides the entry point
for the unified chat interface.

**Validates: All requirements**
"""

import logging
from pathlib import Path

from .config import CHAT_CONFIG, LOG_DIR
from .storage import ChatHistoryStore
from .session_manager import ChatSessionManager
from .router import QueryRouter
from .handlers import (
    SalesforceMetadataHandler,
    RequirementAnalysisHandler,
    KnowledgeBaseHandler,
    GeneralQAHandler
)
from .interface import ChatInterface


# Configure logging
logging.basicConfig(
    filename=str(LOG_DIR / "unified_chat.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)


def initialize_database(db_path: str) -> None:
    """Initialize database on first run.
    
    **Validates: Requirement 3.1** (database initialization)
    
    Args:
        db_path: Path to database file
    """
    db_file = Path(db_path)
    
    if not db_file.exists():
        logger.info(f"Creating new database: {db_path}")
        store = ChatHistoryStore(db_path)
        store.close()
        logger.info("Database initialized successfully")
    else:
        logger.info(f"Database already exists: {db_path}")


def create_app(org_id: str = "default", sf_mode: str = None) -> ChatInterface:
    """Create and wire all components together.
    
    **Validates: All requirements**
    
    Args:
        org_id: Organization identifier
        sf_mode: Salesforce mode ("mock" or "live")
        
    Returns:
        ChatInterface instance ready to use
    """
    logger.info("Initializing Unified Intelligent Chat application")
    
    # Use config or override
    sf_mode = sf_mode or CHAT_CONFIG["sf_mode"]
    
    # Initialize database
    initialize_database(CHAT_CONFIG["db_path"])
    
    # Create storage
    storage = ChatHistoryStore(db_path=CHAT_CONFIG["db_path"])
    logger.info("ChatHistoryStore initialized")
    
    # Cleanup old sessions on startup
    cleaned = storage.cleanup_old_sessions(days=CHAT_CONFIG["session_retention_days"])
    if cleaned > 0:
        logger.info(f"Cleaned up {cleaned} old sessions on startup")
    
    # Create session manager
    session_manager = ChatSessionManager(storage=storage)
    logger.info("ChatSessionManager initialized")
    
    # Create handlers
    handlers = {
        "salesforce_org": SalesforceMetadataHandler(sf_mode=sf_mode),
        "requirement_analysis": RequirementAnalysisHandler(sf_mode=sf_mode),
        "knowledge_base": KnowledgeBaseHandler(),
        "general_qa": GeneralQAHandler()
    }
    logger.info(f"Initialized {len(handlers)} handlers")
    
    # Create router
    router = QueryRouter(handlers=handlers)
    logger.info("QueryRouter initialized")
    
    # Create interface
    interface = ChatInterface(
        session_manager=session_manager,
        router=router,
        org_id=org_id
    )
    logger.info("ChatInterface initialized")
    
    logger.info("Application initialization complete")
    return interface


def run_app(org_id: str = "default", sf_mode: str = None) -> None:
    """Run the unified chat application.
    
    Args:
        org_id: Organization identifier
        sf_mode: Salesforce mode
    """
    try:
        app = create_app(org_id=org_id, sf_mode=sf_mode)
        app.render()
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    run_app()
