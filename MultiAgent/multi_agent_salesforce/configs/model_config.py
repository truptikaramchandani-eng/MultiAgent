"""Configuration loader with validation and environment variable override support.

This module provides centralized configuration management for the Multi-Org RAG
Parallel Multi-Agent System. It loads configuration from YAML files, validates
values, and supports environment variable overrides for sensitive data.

**Validates: Requirements 20.1, 20.2, 20.3, 20.4, 20.5, 20.6**
"""

import os
import logging
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from pydantic import BaseModel, Field, field_validator, ValidationError


# Configure basic logging for this module
logger = logging.getLogger(__name__)


class LLMConfig(BaseModel):
    """LLM configuration."""
    model: str = Field(..., description="LLM model name")
    temperature: float = Field(0.7, ge=0.0, le=2.0, description="Temperature for generation")
    max_tokens: int = Field(2048, gt=0, description="Maximum tokens for generation")
    timeout: int = Field(30, gt=0, description="Timeout in seconds")


class EmbeddingConfig(BaseModel):
    """Embedding model configuration."""
    model: str = Field(..., description="Embedding model name")
    batch_size: int = Field(32, gt=0, description="Batch size for embedding generation")
    normalize: bool = Field(True, description="Normalize embeddings to unit length")


class RAGConfig(BaseModel):
    """RAG configuration."""
    chunk_size: int = Field(750, ge=500, le=1000, description="Chunk size in tokens")
    overlap_size: int = Field(100, ge=0, le=200, description="Overlap size in tokens")
    similarity_threshold: float = Field(0.7, ge=0.0, le=1.0, description="Minimum similarity score")
    top_k: int = Field(5, gt=0, le=20, description="Number of results to retrieve")
    max_context_tokens: int = Field(5000, gt=0, description="Maximum context tokens")


class SessionConfig(BaseModel):
    """Session configuration."""
    max_sessions: int = Field(10, ge=1, description="Maximum concurrent sessions")
    session_timeout: int = Field(1800, gt=0, description="Session timeout in seconds")
    max_messages_per_session: int = Field(1000, gt=0, description="Maximum messages per session")


class OrchestratorConfig(BaseModel):
    """Orchestrator configuration."""
    task_timeout: int = Field(60, gt=0, description="Task timeout in seconds")
    max_pending_tasks: int = Field(100, gt=0, description="Maximum pending tasks")
    worker_threads: int = Field(10, gt=0, description="Number of worker threads")


class MultiOrgConfig(BaseModel):
    """Multi-org configuration."""
    max_orgs: int = Field(5, ge=1, description="Maximum number of connected orgs")
    metadata_cache_ttl: int = Field(3600, gt=0, description="Metadata cache TTL in seconds")
    connection_timeout: int = Field(30, gt=0, description="Connection timeout in seconds")


class VectorDBConfig(BaseModel):
    """Vector database configuration."""
    type: str = Field("chromadb", description="Vector DB type")
    persist_directory: str = Field(..., description="Persistence directory")
    collection_name: str = Field(..., description="Collection name")
    distance_metric: str = Field("cosine", description="Distance metric")


class MemoryConfig(BaseModel):
    """Memory configuration."""
    persist_directory: str = Field(..., description="Persistence directory")
    auto_save: bool = Field(True, description="Enable auto-save")
    save_interval: int = Field(1, gt=0, description="Save interval in seconds")
    cleanup_days: int = Field(90, gt=0, description="Days to keep old sessions")


class LoggingComponentConfig(BaseModel):
    """Logging configuration for a component."""
    level: str = Field("INFO", description="Log level")
    file: str = Field(..., description="Log file name")
    
    @field_validator('level')
    @classmethod
    def validate_level(cls, v):
        """Validate log level."""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = Field("INFO", description="Default log level")
    log_directory: str = Field("logs", description="Log directory")
    max_file_size: int = Field(104857600, gt=0, description="Max file size in bytes")
    backup_count: int = Field(5, ge=0, description="Number of backup files")
    format: str = Field(..., description="Log format string")
    components: Dict[str, LoggingComponentConfig] = Field(default_factory=dict)
    
    @field_validator('level')
    @classmethod
    def validate_level(cls, v):
        """Validate log level."""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()


class GuardrailsConfig(BaseModel):
    """Guardrails configuration."""
    enabled: bool = Field(True, description="Enable guardrails")
    classification_timeout: float = Field(0.2, gt=0, description="Classification timeout in seconds")
    salesforce_keywords: list[str] = Field(default_factory=list)
    non_salesforce_keywords: list[str] = Field(default_factory=list)


class PerformanceConfig(BaseModel):
    """Performance configuration."""
    enable_caching: bool = Field(True, description="Enable caching")
    cache_ttl: int = Field(3600, gt=0, description="Cache TTL in seconds")
    max_cache_size: int = Field(1000, gt=0, description="Maximum cache entries")
    connection_pool_size: int = Field(10, gt=0, description="Connection pool size")


class SecurityConfig(BaseModel):
    """Security configuration."""
    encryption_algorithm: str = Field("AES-256", description="Encryption algorithm")
    credentials_file: str = Field(..., description="Credentials file path")
    rate_limit_per_minute: int = Field(100, gt=0, description="Rate limit per minute")
    session_timeout: int = Field(1800, gt=0, description="Session timeout in seconds")


class PDFIngestionConfig(BaseModel):
    """PDF ingestion configuration."""
    raw_pdfs_directory: str = Field(..., description="Raw PDFs directory")
    supported_formats: list[str] = Field(default_factory=lambda: ["pdf"])
    use_ocr: bool = Field(False, description="Enable OCR")
    ocr_language: str = Field("eng", description="OCR language")
    max_file_size: int = Field(52428800, gt=0, description="Max file size in bytes")


class UIColorPalette(BaseModel):
    """UI color palette."""
    primary_background: str
    sidebar_cards: str
    buttons_highlights: str
    text_accent: str


class UILayout(BaseModel):
    """UI layout configuration."""
    min_width: int = Field(1280, gt=0)
    max_width: int = Field(3840, gt=0)
    sidebar_width: int = Field(250, gt=0)
    right_sidebar_width: int = Field(300, gt=0)


class UIConfig(BaseModel):
    """UI configuration."""
    theme: str = Field("dark", description="UI theme")
    color_palette: UIColorPalette
    layout: UILayout
    refresh_interval: int = Field(500, gt=0, description="Refresh interval in milliseconds")


class SystemConfig(BaseModel):
    """Complete system configuration."""
    llm: LLMConfig
    embedding: EmbeddingConfig
    rag: RAGConfig
    session: SessionConfig
    orchestrator: OrchestratorConfig
    multi_org: MultiOrgConfig
    vector_db: VectorDBConfig
    memory: MemoryConfig
    logging: LoggingConfig
    guardrails: GuardrailsConfig
    performance: PerformanceConfig
    security: SecurityConfig
    pdf_ingestion: PDFIngestionConfig
    ui: UIConfig


class ConfigLoader:
    """Configuration loader with validation and environment variable override support.
    
    This class loads configuration from YAML files, validates all values against
    expected types and ranges, and supports environment variable overrides for
    sensitive configuration like API keys and passwords.
    
    **Validates: Requirements 20.1, 20.2, 20.3, 20.4, 20.5, 20.6**
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize configuration loader.
        
        Args:
            config_path: Path to configuration file. If None, uses default location.
        """
        if config_path is None:
            # Default to configs/settings.yaml relative to this file
            config_path = Path(__file__).parent / "settings.yaml"
        
        self.config_path = Path(config_path)
        self._config: Optional[SystemConfig] = None
    
    def load(self) -> SystemConfig:
        """Load and validate configuration.
        
        Returns:
            SystemConfig: Validated configuration object
            
        Raises:
            FileNotFoundError: If configuration file does not exist
            ValidationError: If configuration is invalid
            yaml.YAMLError: If YAML parsing fails
        """
        # Requirement 20.1: Load configuration from YAML file
        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}. "
                f"Please ensure the configuration file exists in the /configs/ directory."
            )
        
        try:
            with open(self.config_path, 'r') as f:
                raw_config = yaml.safe_load(f)
        except yaml.YAMLError as e:
            # Requirement 20.3: Fail fast with descriptive error message
            raise ValueError(
                f"Failed to parse configuration file {self.config_path}: {e}"
            ) from e
        
        # Requirement 20.4: Support environment variable overrides
        raw_config = self._apply_env_overrides(raw_config)
        
        try:
            # Requirement 20.5: Validate configuration values
            self._config = SystemConfig(**raw_config)
        except ValidationError as e:
            # Requirement 20.3: Fail fast with descriptive error message
            error_messages = []
            for error in e.errors():
                field = '.'.join(str(loc) for loc in error['loc'])
                msg = error['msg']
                error_messages.append(f"  - {field}: {msg}")
            
            raise ValueError(
                f"Configuration validation failed:\n" + "\n".join(error_messages)
            ) from e
        
        # Requirement 20.6: Log active configuration at startup
        self._log_configuration()
        
        return self._config
    
    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply environment variable overrides for sensitive configuration.
        
        Supports the following environment variables:
        - LLM_MODEL: Override LLM model
        - LLM_API_KEY: LLM API key (not in config file)
        - EMBEDDING_MODEL: Override embedding model
        - SALESFORCE_USERNAME: Salesforce username
        - SALESFORCE_PASSWORD: Salesforce password
        - SALESFORCE_SECURITY_TOKEN: Salesforce security token
        - ENCRYPTION_KEY: Encryption key for credentials
        
        Args:
            config: Raw configuration dictionary
            
        Returns:
            Configuration dictionary with environment overrides applied
        """
        # LLM configuration overrides
        if 'LLM_MODEL' in os.environ:
            config.setdefault('llm', {})['model'] = os.environ['LLM_MODEL']
        
        # Embedding configuration overrides
        if 'EMBEDDING_MODEL' in os.environ:
            config.setdefault('embedding', {})['model'] = os.environ['EMBEDDING_MODEL']
        
        # Note: Sensitive values like API keys, passwords, and tokens are not stored
        # in the config object but are accessed directly from environment variables
        # when needed by the respective components
        
        return config
    
    def _log_configuration(self) -> None:
        """Log the active configuration at startup.
        
        Logs key configuration parameters without exposing sensitive values.
        """
        if self._config is None:
            return
        
        logger.info("=" * 60)
        logger.info("Multi-Org RAG Parallel Multi-Agent System Configuration")
        logger.info("=" * 60)
        logger.info(f"LLM Model: {self._config.llm.model}")
        logger.info(f"Embedding Model: {self._config.embedding.model}")
        logger.info(f"Chunk Size: {self._config.rag.chunk_size} tokens")
        logger.info(f"Overlap Size: {self._config.rag.overlap_size} tokens")
        logger.info(f"Similarity Threshold: {self._config.rag.similarity_threshold}")
        logger.info(f"Max Sessions: {self._config.session.max_sessions}")
        logger.info(f"Task Timeout: {self._config.orchestrator.task_timeout}s")
        logger.info(f"Max Orgs: {self._config.multi_org.max_orgs}")
        logger.info(f"Vector DB: {self._config.vector_db.type}")
        logger.info(f"Log Level: {self._config.logging.level}")
        logger.info(f"Guardrails Enabled: {self._config.guardrails.enabled}")
        logger.info("=" * 60)
    
    def get_config(self) -> SystemConfig:
        """Get the loaded configuration.
        
        Returns:
            SystemConfig: Loaded configuration
            
        Raises:
            RuntimeError: If configuration has not been loaded
        """
        if self._config is None:
            raise RuntimeError(
                "Configuration has not been loaded. Call load() first."
            )
        return self._config
    
    @staticmethod
    def get_env_variable(name: str, required: bool = False, default: Optional[str] = None) -> Optional[str]:
        """Get environment variable with optional requirement check.
        
        Args:
            name: Environment variable name
            required: Whether the variable is required
            default: Default value if not found
            
        Returns:
            Environment variable value or default
            
        Raises:
            ValueError: If required variable is not found
        """
        value = os.environ.get(name, default)
        if required and value is None:
            raise ValueError(
                f"Required environment variable '{name}' is not set. "
                f"Please set this variable before starting the application."
            )
        return value


# Global configuration instance
_config_loader: Optional[ConfigLoader] = None


def load_config(config_path: Optional[Path] = None) -> SystemConfig:
    """Load system configuration.
    
    This is the main entry point for loading configuration. It creates a global
    ConfigLoader instance and loads the configuration.
    
    Args:
        config_path: Optional path to configuration file
        
    Returns:
        SystemConfig: Validated configuration object
    """
    global _config_loader
    _config_loader = ConfigLoader(config_path)
    return _config_loader.load()


def get_config() -> SystemConfig:
    """Get the loaded system configuration.
    
    Returns:
        SystemConfig: Loaded configuration
        
    Raises:
        RuntimeError: If configuration has not been loaded
    """
    if _config_loader is None:
        raise RuntimeError(
            "Configuration has not been loaded. Call load_config() first."
        )
    return _config_loader.get_config()
