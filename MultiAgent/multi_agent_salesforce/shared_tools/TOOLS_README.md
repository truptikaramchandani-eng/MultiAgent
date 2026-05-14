# Unified Tools Documentation

This directory contains the consolidated tool layer used across all agents and the unified chat interface.

## Architecture

The unified tools are split into two main files:

1. **`tools.py`** - Tool definitions (schemas, descriptions, input parameters)
2. **`tools_impl.py`** - Tool implementations (actual logic)

This separation allows for:
- Easy tool discovery and documentation
- Consistent tool interfaces across all agents
- Centralized maintenance and updates
- Reusability across different contexts

## Tool Categories

### 1. Salesforce Tools

Tools for interacting with Salesforce orgs:

- **`validate_salesforce_connection`** - Validate credentials and test connectivity
- **`fetch_salesforce_metadata`** - Fetch org metadata (objects, fields, relationships)
- **`describe_salesforce_object`** - Get detailed description of a specific object

### 2. RAG (Knowledge Base) Tools

Tools for querying the RAG knowledge base:

- **`query_knowledge_base`** - Search for relevant documentation and best practices
- **`get_rag_context`** - Get contextual information for a specific topic

### 3. Requirement Analysis Tools

Tools for analyzing and validating requirements:

- **`extract_requirement_sections`** - Extract structured sections from raw text
- **`validate_requirements`** - Validate requirements for completeness and clarity

### 4. Scope Analysis Tools

Tools for project scope analysis:

- **`analyze_scope`** - Determine in-scope, out-of-scope, assumptions, and constraints

### 5. Solution Design Tools

Tools for designing Salesforce solutions:

- **`design_solution_architecture`** - Design LWC, Apex, Flows, and data model

### 6. Utility Tools

General-purpose utility tools:

- **`format_metadata_summary`** - Format metadata into human-readable summary
- **`validate_json_structure`** - Validate JSON against expected schema

## Usage

### From Chat Handlers

```python
from shared_tools.tools_impl import fetch_salesforce_metadata

result = fetch_salesforce_metadata(
    username="user@example.com",
    password="password",
    security_token="token",
    mode="mock"
)

if result["status"] == "success":
    metadata = result["metadata"]
    # Use metadata...
```

### From Agents

```python
from shared_tools import get_tools_by_category, execute_tool

# Get tool definitions for a category
salesforce_tools = get_tools_by_category("salesforce")

# Execute a tool
result = execute_tool(
    "fetch_salesforce_metadata",
    username="user@example.com",
    password="password",
    mode="mock"
)
```

### Tool Execution Pattern

All tools follow a consistent execution pattern:

1. **Input**: Tool-specific parameters (defined in `tools.py`)
2. **Processing**: Implementation logic (in `tools_impl.py`)
3. **Output**: Standardized result dictionary with:
   - `status`: "success" or "error"
   - `data`: Tool-specific result data (on success)
   - `error`: Error message (on failure)
   - Additional metadata fields

## Error Handling

All tools implement consistent error handling:

```python
{
    "status": "error",
    "error": "Error message",
    "message": "User-friendly error description",
    "suggested_actions": ["Action 1", "Action 2"]  # Optional
}
```

## Adding New Tools

To add a new tool:

1. **Define the tool** in `tools.py`:
   ```python
   {
       "name": "my_new_tool",
       "description": "What the tool does",
       "input_schema": {
           "type": "object",
           "properties": {
               "param1": {"type": "string", "description": "..."}
           },
           "required": ["param1"]
       }
   }
   ```

2. **Implement the tool** in `tools_impl.py`:
   ```python
   def my_new_tool(param1: str) -> Dict[str, Any]:
       try:
           # Implementation
           return {"status": "success", "result": ...}
       except Exception as e:
           return {"status": "error", "error": str(e)}
   ```

3. **Register the tool** in `TOOL_IMPLEMENTATIONS` dict:
   ```python
   TOOL_IMPLEMENTATIONS = {
       ...
       "my_new_tool": my_new_tool
   }
   ```

4. **Export from `__init__.py`** (if needed for direct imports)

## Migration from Agent-Specific Tools

The old agent-specific tool files have been deprecated:
- `agents/requirement_agent/tools.py` → Use `shared_tools/tools.py`
- `agents/rag_agent/tools.py` → Use `shared_tools/tools.py`
- `agents/scope_agent/tools.py` → Use `shared_tools/tools.py`
- `agents/solution_agent/tools.py` → Use `shared_tools/tools.py`

All functionality has been consolidated into the unified tool layer.

## Testing

Test tools using the `execute_tool` function:

```python
from shared_tools.tools_impl import execute_tool

# Test Salesforce connection
result = execute_tool(
    "validate_salesforce_connection",
    username="test@example.com",
    password="test123",
    mode="mock"
)

assert result["status"] == "success"
assert result["connected"] == True
```

## Benefits of Unified Tools

1. **Consistency** - All tools follow the same patterns and conventions
2. **Reusability** - Tools can be used across agents and interfaces
3. **Maintainability** - Single source of truth for tool logic
4. **Discoverability** - Easy to find and understand available tools
5. **Testing** - Centralized testing of tool functionality
6. **Documentation** - Single place for tool documentation

## Future Enhancements

Planned improvements:
- Tool versioning for backward compatibility
- Tool performance metrics and monitoring
- Tool caching for expensive operations
- Tool composition (chaining tools together)
- Tool access control and permissions
