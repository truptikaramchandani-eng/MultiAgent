# Bugfix Requirements Document

## Introduction

The multi-agent Salesforce solutioning system has several quality gaps across its three agents (`requirement_agent`, `scope_agent`, `solution_agent`) and its Streamlit UI (`ui/app.py`). These gaps cause the agents to produce low-quality, generic outputs regardless of the actual requirement text, and the UI provides poor feedback and usability during pipeline execution. The improvements target tool schema completeness, agent prompt richness, fallback logic quality, and UI interactivity.

---

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN `requirement_agent/tools.py` is used as a tool definition, THEN the system provides only a bare `text` property in `input_schema` with no field description, no `required` array, and no indication of what the field represents.

1.2 WHEN `scope_agent/tools.py` is used as a tool definition, THEN the system exposes an empty `input_schema` (`{"type": "object"}`) with no properties, no descriptions, and no required fields, giving the LLM no schema guidance.

1.3 WHEN `solution_agent/tools.py` is used as a tool definition, THEN the system exposes an empty `input_schema` (`{"type": "object"}`) with no properties, no descriptions, and no required fields.

1.4 WHEN the `requirement_agent` processes a requirement text, THEN the system uses simple keyword matching in `tool_impl.py` with no enrichment fallback, producing empty or near-empty lists for requirements that do not contain exact trigger keywords (e.g. "goal", "must", "user").

1.5 WHEN the `scope_agent` falls back to `tool_impl.py`, THEN the system returns hardcoded generic strings ("Custom external billing engine implementation", "Legacy data migration execution") that are unrelated to the actual requirement input.

1.6 WHEN the `solution_agent` falls back to `tool_impl.py`, THEN the system returns hardcoded component names ("Requirement Intake Console", "PipelineOrchestratorService") that are not derived from the actual scope or metadata.

1.7 WHEN the `requirement_agent` prompt is used, THEN the system provides only 3 terse lines with no output format guidance, no Salesforce domain context, and no instructions on how to handle ambiguous or incomplete requirements.

1.8 WHEN the `scope_agent` prompt is used, THEN the system provides only 3 terse lines with no guidance on how to distinguish in-scope from out-of-scope items, no Salesforce-specific scope patterns, and no output format instructions.

1.9 WHEN the `solution_agent` prompt is used, THEN the system provides only 5 lines with no guidance on how to map scope items to specific Salesforce components, no examples of LWC/Apex/Flow decision criteria, and no instructions on using metadata fields.

1.10 WHEN the pipeline is running in the UI, THEN the system shows only a single shared progress bar and a text status placeholder with no per-section loading indicators, making it unclear which stage is active.

1.11 WHEN a pipeline stage fails with an exception, THEN the system displays the raw Python traceback via `st.exception()` with no user-friendly error message or recovery suggestion.

1.12 WHEN the pipeline completes successfully, THEN the system provides no way to copy or download the results, requiring users to manually select and copy text from the UI.

1.13 WHEN the user opens the sidebar, THEN the system shows credential input fields but no "Test Connection" button, so users cannot verify their Salesforce credentials before running the full pipeline.

1.14 WHEN the pipeline completes, THEN the system shows no progress feedback between individual pipeline stages beyond updating a single shared status label.

---

### Expected Behavior (Correct)

2.1 WHEN `requirement_agent/tools.py` is used as a tool definition, THEN the system SHALL provide a fully described `input_schema` with a `text` property that includes a `description` field, a `type`, and a `required` array marking `text` as required.

2.2 WHEN `scope_agent/tools.py` is used as a tool definition, THEN the system SHALL provide an `input_schema` with a `requirement_output` property that includes a `description`, a `type` of `object`, and nested `properties` describing each expected key (`functional_requirements`, `business_requirements`, `users`, `entities`), plus a `required` array.

2.3 WHEN `solution_agent/tools.py` is used as a tool definition, THEN the system SHALL provide an `input_schema` with `scope_output` and `metadata` properties, each with a `description`, a `type`, and nested `properties` describing their expected keys, plus a `required` array.

2.4 WHEN the `requirement_agent` processes a requirement text and keyword matching produces empty sections, THEN the system SHALL apply enrichment fallback logic that distributes non-empty sentences across sections using heuristic scoring, ensuring no section is left empty when the input text is non-trivial.

2.5 WHEN the `scope_agent` falls back to `tool_impl.py`, THEN the system SHALL derive `in_scope` items from the actual functional and business requirements in the input, and SHALL derive `out_of_scope`, `assumptions`, and `dependencies` using context-aware heuristics rather than hardcoded strings.

2.6 WHEN the `solution_agent` falls back to `tool_impl.py`, THEN the system SHALL derive LWC, Apex, and Flow component names from the actual in-scope items and metadata objects rather than returning hardcoded generic names.

2.7 WHEN the `requirement_agent` prompt is used, THEN the system SHALL provide a detailed prompt that includes: the agent's role, the expected JSON output schema with field descriptions, Salesforce domain context (standard objects, user roles), instructions for handling ambiguous input, and a reminder to return only valid JSON.

2.8 WHEN the `scope_agent` prompt is used, THEN the system SHALL provide a detailed prompt that includes: the agent's role, criteria for classifying items as in-scope vs out-of-scope in a Salesforce context, the expected JSON output schema, and instructions for deriving assumptions and dependencies from requirement analysis output.

2.9 WHEN the `solution_agent` prompt is used, THEN the system SHALL provide a detailed prompt that includes: the agent's role, decision criteria for choosing LWC vs Apex vs Flow, guidance on mapping scope items to Salesforce components, instructions for using metadata fields in data model recommendations, and the expected JSON output schema.

2.10 WHEN the pipeline is running in the UI, THEN the system SHALL display a per-section spinner or status indicator for each of the three pipeline stages (Requirement Analysis, Scope Understanding, Solution Design), making the active stage visually distinct.

2.11 WHEN a pipeline stage fails with an exception, THEN the system SHALL display a user-friendly error message identifying which stage failed, along with an expandable detail section containing the technical error, rather than a raw traceback.

2.12 WHEN the pipeline completes successfully, THEN the system SHALL provide a "Download Results" button that exports the full pipeline output as a JSON file, and SHALL provide copy-to-clipboard buttons for each result section.

2.13 WHEN the user opens the sidebar, THEN the system SHALL display a "Test Connection" button that validates the provided credentials against the selected mode and shows a success or failure indicator without running the full pipeline.

2.14 WHEN the pipeline transitions between stages, THEN the system SHALL update a stage-level status display showing completed stages with a checkmark, the active stage with a spinner, and pending stages as neutral, providing clear multi-stage progress feedback.

---

### Unchanged Behavior (Regression Prevention)

3.1 WHEN the pipeline runs end-to-end with valid credentials and requirement text, THEN the system SHALL CONTINUE TO execute all three agents sequentially and return a result dict with keys `requirement_analysis`, `scope_understanding`, and `solution_design`.

3.2 WHEN the `requirement_agent` receives non-empty requirement text, THEN the system SHALL CONTINUE TO return a dict with keys `business_requirements`, `functional_requirements`, `users`, `entities`, `inputs`, and `outputs`, each containing a list of strings.

3.3 WHEN the `scope_agent` receives a valid requirement analysis dict, THEN the system SHALL CONTINUE TO return a dict with keys `in_scope`, `out_of_scope`, `assumptions`, and `dependencies`, each containing a list of strings.

3.4 WHEN the `solution_agent` receives a valid scope dict and metadata dict, THEN the system SHALL CONTINUE TO return a dict with keys `architecture` (containing `lwc`, `apex`, `flows`), `data_model`, and `integrations`.

3.5 WHEN the Ollama LLM is unavailable or returns invalid JSON, THEN the system SHALL CONTINUE TO fall back to the `tool_impl.py` result and return a valid structured output without raising an unhandled exception.

3.6 WHEN the pipeline is run in `mock` mode, THEN the system SHALL CONTINUE TO authenticate successfully with only username and password (no security token required) and use the mock Salesforce metadata.

3.7 WHEN the pipeline is run in `live` mode, THEN the system SHALL CONTINUE TO require a security token and attempt real Salesforce authentication via `simple_salesforce`.

3.8 WHEN a requirement document is uploaded as a file, THEN the system SHALL CONTINUE TO parse it and use its text content as the requirement input, with the temporary file cleaned up after the pipeline run.

3.9 WHEN the UI renders pipeline results, THEN the system SHALL CONTINUE TO display all three result sections (Requirement Analysis, Scope Understanding, Solution Design) with their respective list fields, and SHALL CONTINUE TO show raw JSON when the "Show raw JSON" toggle is enabled.

3.10 WHEN the `format_output` function in any agent's formatter is called with a valid payload dict, THEN the system SHALL CONTINUE TO validate it through the Pydantic schema and return a plain dict via `model_dump()`.
