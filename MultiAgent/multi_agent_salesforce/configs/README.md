# Configuration Module

This module provides centralized configuration management for the Multi-Org RAG Parallel Multi-Agent System.

## Overview

The configuration system loads settings from YAML files, validates all values against expected types and ranges, and supports environment variable overrides for sensitive data like API keys and passwords.

**Validates: Requirements 20.1, 20.2, 20.3, 20.4, 20.5, 20.6**

## Files

- `settings.yaml` - Main configuration file with all system parameters
- `model_config.py` - Configuration loader with validation logic
- `README.md` - This documentation file

## Usage

### Basic Usage

```python
from configs.model_config import load_config

# Load configuration at application startup
config = load_config()

# Access configuration values
print(f"LLM Model: {config.llm.model}")
print(f"Max Sessions: {config.session.max_sessions}")
print(f"Chunk Size: {config.rag.chunk_size}")
```

### Environment Variable Overrides

The configuration system supports environment variable overrides for sensitive values:

```bash
# Override LLM model
export LLM_MODEL="gpt-4"

# Override embedding model
export EMBEDDING_MODEL="custom-embedding-model"

# Set API keys (not stored in config file)
export LLM_API_KEY="your-api-key"
export SALESFORCE_USERNAME="your-username"
export SALESFORCE_PASSWORD="your-password"
export SALESFORCE_SECURITY_TOKEN="your-token"
export ENCRYPTION_KEY="your-encryption-key"
```

### Accessing Environment Variables

```python
from configs.model_config import ConfigLoader

# Get required environment variable
api_key = ConfigLoader.get_env_variable('LLM_API_KEY', required=True)

# Get optional environment variable with default
username = ConfigLoader.get_env_variable('SALESFORCE_USERNAME', default='default@example.com')
```

## Configuration Parameters

### LLM Configuration
- `model`: LLM model name (default: "gemini-1.5-flash")
- `temperature`: Generation temperature (0.0-2.0, default: 0.7)
- `max_tokens`: Maximum tokens for generation (default: 2048)
- `timeout`: Request timeout in seconds (default: 30)

### Embedding Configuration
- `model`: Embedding model name (default: "sentence-transformers/all-MiniLM-L6-v2")
- `batch_size`: Batch size for embedding generation (default: 32)
- `normalize`: Normalize embeddings to unit length (default: true)

### RAG Configuration
- `chunk_size`: Chunk size in tokens (500-1000, default: 750)
- `overlap_size`: Overlap size in tokens (0-200, default: 100)
- `similarity_threshold`: Minimum similarity score (0.0-1.0, default: 0.7)
- `top_k`: Number of results to retrieve (1-20, default: 5)
- `max_context_tokens`: Maximum context tokens (default: 5000)

### Session Configuration
- `max_sessions`: Maximum concurrent sessions (default: 10)
- `session_timeout`: Session timeout in seconds (default: 1800)
- `max_messages_per_session`: Maximum messages per session (default: 1000)

### Orchestrator Configuration
- `task_timeout`: Task timeout in seconds (default: 60)
- `max_pending_tasks`: Maximum pending tasks (default: 100)
- `worker_threads`: Number of worker threads (default: 10)

### Multi-Org Configuration
- `max_orgs`: Maximum number of connected orgs (default: 5)
- `metadata_cache_ttl`: Metadata cache TTL in seconds (default: 3600)
- `connection_timeout`: Connection timeout in seconds (default: 30)

### Vector Database Configuration
- `type`: Vector DB type (default: "chromadb")
- `persist_directory`: Persistence directory (default: "knowledge_base/vector_store")
- `collection_name`: Collection name (default: "salesforce_knowledge")
- `distance_metric`: Distance metric (default: "cosine")

### Memory Configuration
- `persist_directory`: Persistence directory (default: "memory/sessions")
- `auto_save`: Enable auto-save (default: true)
- `save_interval`: Save interval in seconds (default: 1)
- `cleanup_days`: Days to keep old sessions (default: 90)

### Logging Configuration
- `level`: Default log level (default: "INFO")
- `log_directory`: Log directory (default: "logs")
- `max_file_size`: Max file size in bytes (default: 104857600)
- `backup_count`: Number of backup files (default: 5)
- `format`: Log format string
- `components`: Component-specific logging configuration

### Guardrails Configuration
- `enabled`: Enable guardrails (default: true)
- `classification_timeout`: Classification timeout in seconds (default: 0.2)
- `salesforce_keywords`: List of Salesforce-related keywords
- `non_salesforce_keywords`: List of non-Salesforce keywords

### Performance Configuration
- `enable_caching`: Enable caching (default: true)
- `cache_ttl`: Cache TTL in seconds (default: 3600)
- `max_cache_size`: Maximum cache entries (default: 1000)
- `connection_pool_size`: Connection pool size (default: 10)

### Security Configuration
- `encryption_algorithm`: Encryption algorithm (default: "AES-256")
- `credentials_file`: Credentials file path (default: "multi_org/credentials.enc")
- `rate_limit_per_minute`: Rate limit per minute (default: 100)
- `session_timeout`: Session timeout in seconds (default: 1800)

### PDF Ingestion Configuration
- `raw_pdfs_directory`: Raw PDFs directory (default: "knowledge_base/raw_pdfs")
- `supported_formats`: Supported file formats (default: ["pdf"])
- `use_ocr`: Enable OCR (default: false)
- `ocr_language`: OCR language (default: "eng")
- `max_file_size`: Max file size in bytes (default: 52428800)

### UI Configuration
- `theme`: UI theme (default: "dark")
- `color_palette`: Color palette configuration
- `layout`: Layout configuration
- `refresh_interval`: Refresh interval in milliseconds (default: 500)

## Validation

The configuration system validates all values at load time:

- **Type Validation**: Ensures values match expected types (string, int, float, bool)
- **Range Validation**: Ensures numeric values are within valid ranges
- **Required Fields**: Ensures all required fields are present
- **Fail Fast**: Raises descriptive errors immediately if validation fails

## Error Handling

### Missing Configuration File
```
FileNotFoundError: Configuration file not found: /path/to/config.yaml.
Please ensure the configuration file exists in the /configs/ directory.
```

### Invalid Configuration Values
```
ValueError: Configuration validation failed:
  - rag.chunk_size: ensure this value is greater than or equal to 500
  - session.max_sessions: ensure this value is greater than or equal to 1
```

### Missing Required Environment Variable
```
ValueError: Required environment variable 'LLM_API_KEY' is not set.
Please set this variable before starting the application.
```

## Logging

The configuration loader logs the active configuration at startup:

```
============================================================
Multi-Org RAG Parallel Multi-Agent System Configuration
============================================================
LLM Model: gemini-1.5-flash
Embedding Model: sentence-transformers/all-MiniLM-L6-v2
Chunk Size: 750 tokens
Overlap Size: 100 tokens
Similarity Threshold: 0.7
Max Sessions: 10
Task Timeout: 60s
Max Orgs: 5
Vector DB: chromadb
Log Level: INFO
Guardrails Enabled: True
============================================================
```

## Testing

Run the configuration tests:

```bash
pytest tests/test_config.py -v
```

## Requirements Coverage

This module satisfies the following requirements:

- **Requirement 20.1**: Configuration loaded from YAML file in /configs/ directory
- **Requirement 20.2**: Support for all required configuration parameters
- **Requirement 20.3**: Fail fast at startup with descriptive error messages
- **Requirement 20.4**: Environment variable overrides for sensitive configuration
- **Requirement 20.5**: Validation of configuration values against expected types and ranges
- **Requirement 20.6**: Logging of active configuration at startup
