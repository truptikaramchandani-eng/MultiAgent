# Agent UI Improvements — Tasks

## Task List

- [x] 1. Enrich tool schemas in all three agents' `tools.py` files
  - [x] 1.1 Enrich `requirement_agent/tools.py`: add `description` to the `text` property and add a `required` array
  - [x] 1.2 Enrich `scope_agent/tools.py`: replace empty `input_schema` with a fully described `requirement_output` property including nested properties and a `required` array
  - [x] 1.3 Enrich `solution_agent/tools.py`: replace empty `input_schema` with fully described `scope_output` and `metadata` properties including nested properties and a `required` array

- [x] 2. Improve agent prompts in all three agents' `prompt.py` files
  - [x] 2.1 Expand `requirement_agent/prompt.py`: add role description, expected JSON output schema, Salesforce domain context, ambiguous-input handling instructions, and JSON-only reminder
  - [x] 2.2 Expand `scope_agent/prompt.py`: add role description, in-scope vs out-of-scope classification criteria, expected JSON output schema, and instructions for deriving assumptions and dependencies
  - [x] 2.3 Expand `solution_agent/prompt.py`: add role description, LWC vs Apex vs Flow decision criteria, scope-to-component mapping guidance, metadata usage instructions, and expected JSON output schema

- [x] 3. Improve fallback logic in all three agents' `tool_impl.py` files
  - [x] 3.1 Add enrichment fallback to `requirement_agent/tool_impl.py`: when keyword matching produces empty sections and the input is non-trivial, distribute sentences to sections using heuristic scoring so no section is left empty
  - [x] 3.2 Replace hardcoded fallbacks in `scope_agent/tool_impl.py`: derive `out_of_scope` from requirements not in `in_scope`; derive `assumptions` and `dependencies` using context-aware heuristics based on the input content
  - [x] 3.3 Replace hardcoded fallbacks in `solution_agent/tool_impl.py`: derive LWC, Apex, and Flow component names from actual `in_scope` items rather than returning hardcoded generic names

- [x] 4. Improve the Streamlit UI in `ui/app.py`
  - [x] 4.1 Replace the single shared progress bar and status placeholder with per-stage status indicators (spinner while active, checkmark when complete, neutral when pending)
  - [x] 4.2 Replace `st.exception(exc)` with a user-friendly error message identifying the failed stage, plus an expandable section containing the technical detail
  - [x] 4.3 Add a "Download Results as JSON" button after a successful pipeline run using `st.download_button`
  - [x] 4.4 Add copy-to-clipboard capability for each result section
  - [x] 4.5 Add a "Test Connection" button in the sidebar that validates credentials against the selected mode and shows a success/failure indicator without running the full pipeline

- [x] 5. Write and run tests
  - [x] 5.1 Write unit tests for enriched tool schemas (assert `properties`, `required`, and `description` fields are present in all three `tools.py` files)
  - [x] 5.2 Write unit tests for expanded prompts (assert minimum line count, presence of JSON schema, and Salesforce domain keywords in all three `prompt.py` files)
  - [x] 5.3 Write unit tests for `requirement_agent/tool_impl.py` enrichment fallback (assert no section is empty for non-trivial input that previously produced empty sections)
  - [x] 5.4 Write unit tests for `scope_agent/tool_impl.py` (assert `out_of_scope` is derived from input, not hardcoded)
  - [x] 5.5 Write unit tests for `solution_agent/tool_impl.py` (assert component names are derived from `in_scope` items)
  - [x] 5.6 Write property-based tests for output shape preservation: generate arbitrary inputs and assert all three `tool_impl.py` functions always return dicts with the correct keys and list-valued fields
  - [x] 5.7 Run the full test suite and confirm all tests pass with no regressions
