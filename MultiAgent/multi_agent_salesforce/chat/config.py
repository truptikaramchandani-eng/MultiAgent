"""Configuration for Unified Intelligent Chat.

**Validates: Requirements 2.4, 3.4, 9.2, 14.3**
"""

from pathlib import Path


# Database configuration
DB_PATH = "data/chat_history.db"

# Session configuration
MAX_SESSIONS_PER_ORG = 100
MAX_MESSAGES_PER_SESSION = 1000
CONTEXT_WINDOW_SIZE = 20
SESSION_RETENTION_DAYS = 30

# Intent classification configuration
INTENT_CONFIDENCE_THRESHOLD = 0.7
CLASSIFICATION_TIMEOUT_MS = 100

# Handler timeout configuration (seconds)
HANDLER_TIMEOUTS = {
    "salesforce_org": 5,
    "requirement_analysis": 60,
    "knowledge_base": 10,
    "general_qa": 10
}

# Salesforce configuration
SF_MODE = "mock"  # "mock" or "live"

# Logging configuration
LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

CHAT_CONFIG = {
    "db_path": DB_PATH,
    "max_sessions_per_org": MAX_SESSIONS_PER_ORG,
    "max_messages_per_session": MAX_MESSAGES_PER_SESSION,
    "context_window_size": CONTEXT_WINDOW_SIZE,
    "session_retention_days": SESSION_RETENTION_DAYS,
    "intent_confidence_threshold": INTENT_CONFIDENCE_THRESHOLD,
    "classification_timeout_ms": CLASSIFICATION_TIMEOUT_MS,
    "handler_timeouts": HANDLER_TIMEOUTS,
    "sf_mode": SF_MODE
}
