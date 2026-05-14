"""Unit tests for configuration loader.

Tests configuration loading, validation, and environment variable overrides.
"""

import os
import pytest
from pathlib import Path
from pydantic import ValidationError
from configs.model_config import ConfigLoader, load_config, SystemConfig


def test_load_valid_config():
    """Test loading valid configuration file."""
    config_path = Path(__file__).parent.parent / "configs" / "settings.yaml"
    loader = ConfigLoader(config_path)
    config = loader.load()
    
    assert isinstance(config, SystemConfig)
    assert config.llm.model is not None
    assert config.embedding.model is not None
    assert 500 <= config.rag.chunk_size <= 1000
    assert config.rag.overlap_size == 100
    assert config.rag.similarity_threshold == 0.7
    assert config.session.max_sessions >= 10
    assert config.orchestrator.task_timeout == 60


def test_config_validation_chunk_size():
    """Test that chunk size validation works."""
    # This test would require creating an invalid config file
    # For now, we verify the validator exists
    config_path = Path(__file__).parent.parent / "configs" / "settings.yaml"
    loader = ConfigLoader(config_path)
    config = loader.load()
    
    # Verify chunk size is within valid range
    assert 500 <= config.rag.chunk_size <= 1000


def test_config_validation_similarity_threshold():
    """Test that similarity threshold validation works."""
    config_path = Path(__file__).parent.parent / "configs" / "settings.yaml"
    loader = ConfigLoader(config_path)
    config = loader.load()
    
    # Verify similarity threshold is within valid range
    assert 0.0 <= config.rag.similarity_threshold <= 1.0


def test_config_logging_levels():
    """Test that logging levels are valid."""
    config_path = Path(__file__).parent.parent / "configs" / "settings.yaml"
    loader = ConfigLoader(config_path)
    config = loader.load()
    
    valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
    assert config.logging.level in valid_levels


def test_env_override_llm_model(monkeypatch):
    """Test environment variable override for LLM model."""
    config_path = Path(__file__).parent.parent / "configs" / "settings.yaml"
    
    # Set environment variable
    monkeypatch.setenv("LLM_MODEL", "test-model")
    
    loader = ConfigLoader(config_path)
    config = loader.load()
    
    assert config.llm.model == "test-model"


def test_env_override_embedding_model(monkeypatch):
    """Test environment variable override for embedding model."""
    config_path = Path(__file__).parent.parent / "configs" / "settings.yaml"
    
    # Set environment variable
    monkeypatch.setenv("EMBEDDING_MODEL", "test-embedding-model")
    
    loader = ConfigLoader(config_path)
    config = loader.load()
    
    assert config.embedding.model == "test-embedding-model"


def test_config_file_not_found():
    """Test that missing config file raises appropriate error."""
    loader = ConfigLoader(Path("nonexistent.yaml"))
    
    with pytest.raises(FileNotFoundError) as exc_info:
        loader.load()
    
    assert "Configuration file not found" in str(exc_info.value)


def test_get_config_before_load():
    """Test that getting config before loading raises error."""
    loader = ConfigLoader()
    
    with pytest.raises(RuntimeError) as exc_info:
        loader.get_config()
    
    assert "Configuration has not been loaded" in str(exc_info.value)


def test_get_env_variable_required():
    """Test getting required environment variable."""
    # Test with existing variable
    os.environ['TEST_VAR'] = 'test_value'
    value = ConfigLoader.get_env_variable('TEST_VAR', required=True)
    assert value == 'test_value'
    
    # Clean up
    del os.environ['TEST_VAR']
    
    # Test with missing required variable
    with pytest.raises(ValueError) as exc_info:
        ConfigLoader.get_env_variable('MISSING_VAR', required=True)
    
    assert "Required environment variable" in str(exc_info.value)


def test_get_env_variable_with_default():
    """Test getting environment variable with default."""
    value = ConfigLoader.get_env_variable('NONEXISTENT_VAR', default='default_value')
    assert value == 'default_value'


def test_config_requirements_coverage():
    """Test that configuration covers all requirements from Requirement 20."""
    config_path = Path(__file__).parent.parent / "configs" / "settings.yaml"
    loader = ConfigLoader(config_path)
    config = loader.load()
    
    # Requirement 20.2: Configuration parameters
    assert hasattr(config.llm, 'model')
    assert hasattr(config.embedding, 'model')
    assert hasattr(config.rag, 'chunk_size')
    assert hasattr(config.rag, 'overlap_size')
    assert hasattr(config.rag, 'similarity_threshold')
    assert hasattr(config.session, 'max_sessions')
    assert hasattr(config.orchestrator, 'task_timeout')
    
    # Verify values meet design specifications
    assert config.session.max_sessions >= 10
    assert config.orchestrator.task_timeout == 60
    assert config.rag.similarity_threshold == 0.7


def test_invalid_yaml_syntax(tmp_path):
    """Test that invalid YAML syntax causes fail-fast with descriptive error."""
    # Create a config file with invalid YAML syntax
    invalid_config = tmp_path / "invalid.yaml"
    invalid_config.write_text("llm:\n  model: 'test\n  invalid: [unclosed")
    
    loader = ConfigLoader(invalid_config)
    
    with pytest.raises(ValueError) as exc_info:
        loader.load()
    
    # Requirement 20.3: Fail fast with descriptive error message
    assert "Failed to parse configuration file" in str(exc_info.value)


def test_invalid_chunk_size_validation(tmp_path):
    """Test that invalid chunk_size value fails validation."""
    # Create a config file with chunk_size outside valid range (500-1000)
    invalid_config = tmp_path / "invalid_chunk.yaml"
    config_content = """
llm:
  model: "test-model"
  temperature: 0.7
  max_tokens: 2048
  timeout: 30
embedding:
  model: "test-embedding"
  batch_size: 32
  normalize: true
rag:
  chunk_size: 400
  overlap_size: 100
  similarity_threshold: 0.7
  top_k: 5
  max_context_tokens: 5000
session:
  max_sessions: 10
  session_timeout: 1800
  max_messages_per_session: 1000
orchestrator:
  task_timeout: 60
  max_pending_tasks: 100
  worker_threads: 10
multi_org:
  max_orgs: 5
  metadata_cache_ttl: 3600
  connection_timeout: 30
vector_db:
  type: "chromadb"
  persist_directory: "test_vector_store"
  collection_name: "test_collection"
  distance_metric: "cosine"
memory:
  persist_directory: "test_memory"
  auto_save: true
  save_interval: 1
  cleanup_days: 90
logging:
  level: "INFO"
  log_directory: "logs"
  max_file_size: 104857600
  backup_count: 5
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  components: {}
guardrails:
  enabled: true
  classification_timeout: 0.2
  salesforce_keywords: []
  non_salesforce_keywords: []
performance:
  enable_caching: true
  cache_ttl: 3600
  max_cache_size: 1000
  connection_pool_size: 10
security:
  encryption_algorithm: "AES-256"
  credentials_file: "test_creds.enc"
  rate_limit_per_minute: 100
  session_timeout: 1800
pdf_ingestion:
  raw_pdfs_directory: "test_pdfs"
  supported_formats: ["pdf"]
  use_ocr: false
  ocr_language: "eng"
  max_file_size: 52428800
ui:
  theme: "dark"
  color_palette:
    primary_background: "#091413"
    sidebar_cards: "#285A48"
    buttons_highlights: "#408A71"
    text_accent: "#B0E4CC"
  layout:
    min_width: 1280
    max_width: 3840
    sidebar_width: 250
    right_sidebar_width: 300
  refresh_interval: 500
"""
    invalid_config.write_text(config_content)
    
    loader = ConfigLoader(invalid_config)
    
    with pytest.raises(ValueError) as exc_info:
        loader.load()
    
    # Requirement 20.3: Fail fast with descriptive error message
    # Requirement 20.5: Validate configuration values
    assert "Configuration validation failed" in str(exc_info.value)
    assert "chunk_size" in str(exc_info.value)


def test_invalid_similarity_threshold_validation(tmp_path):
    """Test that invalid similarity_threshold value fails validation."""
    # Create a config file with similarity_threshold outside valid range (0.0-1.0)
    invalid_config = tmp_path / "invalid_threshold.yaml"
    config_content = """
llm:
  model: "test-model"
  temperature: 0.7
  max_tokens: 2048
  timeout: 30
embedding:
  model: "test-embedding"
  batch_size: 32
  normalize: true
rag:
  chunk_size: 750
  overlap_size: 100
  similarity_threshold: 1.5
  top_k: 5
  max_context_tokens: 5000
session:
  max_sessions: 10
  session_timeout: 1800
  max_messages_per_session: 1000
orchestrator:
  task_timeout: 60
  max_pending_tasks: 100
  worker_threads: 10
multi_org:
  max_orgs: 5
  metadata_cache_ttl: 3600
  connection_timeout: 30
vector_db:
  type: "chromadb"
  persist_directory: "test_vector_store"
  collection_name: "test_collection"
  distance_metric: "cosine"
memory:
  persist_directory: "test_memory"
  auto_save: true
  save_interval: 1
  cleanup_days: 90
logging:
  level: "INFO"
  log_directory: "logs"
  max_file_size: 104857600
  backup_count: 5
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  components: {}
guardrails:
  enabled: true
  classification_timeout: 0.2
  salesforce_keywords: []
  non_salesforce_keywords: []
performance:
  enable_caching: true
  cache_ttl: 3600
  max_cache_size: 1000
  connection_pool_size: 10
security:
  encryption_algorithm: "AES-256"
  credentials_file: "test_creds.enc"
  rate_limit_per_minute: 100
  session_timeout: 1800
pdf_ingestion:
  raw_pdfs_directory: "test_pdfs"
  supported_formats: ["pdf"]
  use_ocr: false
  ocr_language: "eng"
  max_file_size: 52428800
ui:
  theme: "dark"
  color_palette:
    primary_background: "#091413"
    sidebar_cards: "#285A48"
    buttons_highlights: "#408A71"
    text_accent: "#B0E4CC"
  layout:
    min_width: 1280
    max_width: 3840
    sidebar_width: 250
    right_sidebar_width: 300
  refresh_interval: 500
"""
    invalid_config.write_text(config_content)
    
    loader = ConfigLoader(invalid_config)
    
    with pytest.raises(ValueError) as exc_info:
        loader.load()
    
    # Requirement 20.3: Fail fast with descriptive error message
    # Requirement 20.5: Validate configuration values
    assert "Configuration validation failed" in str(exc_info.value)
    assert "similarity_threshold" in str(exc_info.value)


def test_invalid_log_level_validation(tmp_path):
    """Test that invalid log level fails validation."""
    # Create a config file with invalid log level
    invalid_config = tmp_path / "invalid_log_level.yaml"
    config_content = """
llm:
  model: "test-model"
  temperature: 0.7
  max_tokens: 2048
  timeout: 30
embedding:
  model: "test-embedding"
  batch_size: 32
  normalize: true
rag:
  chunk_size: 750
  overlap_size: 100
  similarity_threshold: 0.7
  top_k: 5
  max_context_tokens: 5000
session:
  max_sessions: 10
  session_timeout: 1800
  max_messages_per_session: 1000
orchestrator:
  task_timeout: 60
  max_pending_tasks: 100
  worker_threads: 10
multi_org:
  max_orgs: 5
  metadata_cache_ttl: 3600
  connection_timeout: 30
vector_db:
  type: "chromadb"
  persist_directory: "test_vector_store"
  collection_name: "test_collection"
  distance_metric: "cosine"
memory:
  persist_directory: "test_memory"
  auto_save: true
  save_interval: 1
  cleanup_days: 90
logging:
  level: "INVALID_LEVEL"
  log_directory: "logs"
  max_file_size: 104857600
  backup_count: 5
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  components: {}
guardrails:
  enabled: true
  classification_timeout: 0.2
  salesforce_keywords: []
  non_salesforce_keywords: []
performance:
  enable_caching: true
  cache_ttl: 3600
  max_cache_size: 1000
  connection_pool_size: 10
security:
  encryption_algorithm: "AES-256"
  credentials_file: "test_creds.enc"
  rate_limit_per_minute: 100
  session_timeout: 1800
pdf_ingestion:
  raw_pdfs_directory: "test_pdfs"
  supported_formats: ["pdf"]
  use_ocr: false
  ocr_language: "eng"
  max_file_size: 52428800
ui:
  theme: "dark"
  color_palette:
    primary_background: "#091413"
    sidebar_cards: "#285A48"
    buttons_highlights: "#408A71"
    text_accent: "#B0E4CC"
  layout:
    min_width: 1280
    max_width: 3840
    sidebar_width: 250
    right_sidebar_width: 300
  refresh_interval: 500
"""
    invalid_config.write_text(config_content)
    
    loader = ConfigLoader(invalid_config)
    
    with pytest.raises(ValueError) as exc_info:
        loader.load()
    
    # Requirement 20.3: Fail fast with descriptive error message
    # Requirement 20.5: Validate configuration values
    assert "Configuration validation failed" in str(exc_info.value)
    assert "level" in str(exc_info.value).lower()


def test_missing_required_field_validation(tmp_path):
    """Test that missing required fields fail validation."""
    # Create a config file missing required field (llm.model)
    invalid_config = tmp_path / "missing_field.yaml"
    config_content = """
llm:
  temperature: 0.7
  max_tokens: 2048
  timeout: 30
embedding:
  model: "test-embedding"
  batch_size: 32
  normalize: true
rag:
  chunk_size: 750
  overlap_size: 100
  similarity_threshold: 0.7
  top_k: 5
  max_context_tokens: 5000
session:
  max_sessions: 10
  session_timeout: 1800
  max_messages_per_session: 1000
orchestrator:
  task_timeout: 60
  max_pending_tasks: 100
  worker_threads: 10
multi_org:
  max_orgs: 5
  metadata_cache_ttl: 3600
  connection_timeout: 30
vector_db:
  type: "chromadb"
  persist_directory: "test_vector_store"
  collection_name: "test_collection"
  distance_metric: "cosine"
memory:
  persist_directory: "test_memory"
  auto_save: true
  save_interval: 1
  cleanup_days: 90
logging:
  level: "INFO"
  log_directory: "logs"
  max_file_size: 104857600
  backup_count: 5
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  components: {}
guardrails:
  enabled: true
  classification_timeout: 0.2
  salesforce_keywords: []
  non_salesforce_keywords: []
performance:
  enable_caching: true
  cache_ttl: 3600
  max_cache_size: 1000
  connection_pool_size: 10
security:
  encryption_algorithm: "AES-256"
  credentials_file: "test_creds.enc"
  rate_limit_per_minute: 100
  session_timeout: 1800
pdf_ingestion:
  raw_pdfs_directory: "test_pdfs"
  supported_formats: ["pdf"]
  use_ocr: false
  ocr_language: "eng"
  max_file_size: 52428800
ui:
  theme: "dark"
  color_palette:
    primary_background: "#091413"
    sidebar_cards: "#285A48"
    buttons_highlights: "#408A71"
    text_accent: "#B0E4CC"
  layout:
    min_width: 1280
    max_width: 3840
    sidebar_width: 250
    right_sidebar_width: 300
  refresh_interval: 500
"""
    invalid_config.write_text(config_content)
    
    loader = ConfigLoader(invalid_config)
    
    with pytest.raises(ValueError) as exc_info:
        loader.load()
    
    # Requirement 20.3: Fail fast with descriptive error message
    # Requirement 20.5: Validate configuration values
    assert "Configuration validation failed" in str(exc_info.value)
    assert "model" in str(exc_info.value).lower()
