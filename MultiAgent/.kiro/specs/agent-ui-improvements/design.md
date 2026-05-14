# Agent UI Improvements Bugfix Design

## Overview

The multi-agent Salesforce solutioning system has quality gaps across three agents and the Streamlit UI. The defects fall into four categories:

1. **Thin tool schemas** – `scope_agent/tools.py` and `solution_agent/tools.py` expose empty `input_schema` objects; `requirement_agent/tools.py` has a bare, undescribed `text` property. The LLM receives no schema guidance, producing generic or empty outputs.
2. **Weak agent prompts** – All three `prompt.py` files are 3–5 terse lines with no output format, no Salesforce domain context, and no handling guidance for ambiguous input.
3. **Hardcoded fallback logic** – `scope_agent/tool_impl.py` returns hardcoded out-of-scope strings unrelated to the input; `solution_agent/tool_impl.py` returns hardcoded component names regardless of scope or metadata; `requirement_agent/tool_impl.py` has no enrichment fallback when keyword matching yields empty sections.
4. **Poor UI feedback** – The Streamlit UI uses a single shared progress bar, shows raw Python tracebacks on failure, provides no download/copy capability, and has no "Test Connection" button.

The fix is targeted and minimal: enrich schemas, expand prompts, replace hardcoded fallbacks with input-derived heuristics, and add UI feedback features — without altering the pipeline architecture, agent chaining, or output contracts.

---

## Glossary

- **Bug_Condition (C)**: The set of conditions that trigger defective behaviour — thin schemas, terse prompts, hardcoded fallbacks, or absent UI feedback features.
- **Property (P)**: The desired correct behaviour for each bug condition — enriched schemas, detailed prompts, input-derived fallbacks, and improved UI feedback.
- **Preservation**: All existing pipeline behaviour, output contracts, and UI rendering that must remain unchanged after the fix.
- **`tool_impl.py`**: The fallback implementation file in each agent that is called when the Ollama LLM is unavailable or returns invalid JSON.
- **`tools.py`**: The tool definition file in each agent that declares the `input_schema` passed to the LLM as a tool spec.
- **`prompt.py`**: The system prompt file in each agent that defines the LLM's role and output instructions.
- **`isBugCondition(input)`**: Pseudocode predicate that returns `true` when the input triggers one of the documented defects.
- **`expectedBehavior(result)`**: Pseudocode predicate that returns `true` when the result satisfies the corresponding expected-behaviour clause.

---

## Bug Details

### Bug Condition

The bug manifests across four areas. The `tools.py` files provide insufficient schema guidance to the LLM. The `prompt.py` files provide insufficient role and format guidance. The `tool_impl.py` files return hardcoded or empty data regardless of input. The UI provides inadequate feedback during and after pipeline execution.

**Formal Specification:**

```
FUNCTION isBugCondition(input)
  INPUT: input of type SystemComponent (tools.py | prompt.py | tool_impl.py | ui/app.py)
  OUTPUT: boolean

  IF input IS tools.py FOR scope_agent OR solution_agent
    RETURN input_schema.properties IS EMPTY
  END IF

  IF input IS tools.py FOR requirement_agent
    RETURN input_schema.properties["text"].description IS MISSING
           OR input_schema.required IS MISSING
  END IF

  IF input IS prompt.py FOR ANY agent
    RETURN prompt.line_count <= 5
           AND prompt CONTAINS NO output_schema_example
           AND prompt CONTAINS NO salesforce_domain_context
  END IF

  IF input IS tool_impl.py FOR scope_agent
    RETURN out_of_scope IS hardcoded_list
           AND assumptions IS hardcoded_list
           AND dependencies IS hardcoded_list
  END IF

  IF input IS tool_impl.py FOR solution_agent
    RETURN architecture.lwc IS hardcoded_list
           AND architecture.apex IS hardcoded_list
           AND architecture.flows IS hardcoded_list
  END IF

  IF input IS tool_impl.py FOR requirement_agent
    RETURN any_section IS EMPTY
           AND input_text IS non_trivial
           AND no_enrichment_fallback EXISTS
  END IF

  IF input IS ui/app.py
    RETURN per_stage_spinner IS MISSING
           OR user_friendly_error_message IS MISSING
           OR download_button IS MISSING
           OR test_connection_button IS MISSING
  END IF

  RETURN false
END FUNCTION
```

### Examples

- **Thin schema (scope_agent)**: The LLM receives `{"type": "object"}` with no properties. It cannot infer what `requirement_output` should contain, so it either hallucinates keys or returns an empty object. Expected: a schema with `requirement_output.properties` describing `functional_requirements`, `business_requirements`, `users`, `entities`.
- **Hardcoded fallback (scope_agent)**: Input text describes a "Lead-to-Opportunity conversion" workflow. `derive_scope()` returns `out_of_scope = ["Custom external billing engine implementation", "Legacy data migration execution"]` — completely unrelated to the input. Expected: out-of-scope items derived from what is NOT in `functional_requirements`.
- **Hardcoded fallback (solution_agent)**: Input scope contains `["Create Lead record", "Convert Lead to Opportunity"]`. `build_solution_design()` returns `lwc = ["Requirement Intake Console", ...]` — generic names unrelated to the scope. Expected: component names derived from in-scope items (e.g., `"LeadConversionConsole"`, `"LeadConversionService"`).
- **Empty sections (requirement_agent)**: Input text is `"The platform should enable sales reps to track pipeline stages."` Keyword matching finds no "goal"/"objective" → `business_requirements = []`. Expected: enrichment fallback distributes the sentence to the most relevant section.
- **Raw traceback (UI)**: When the Ollama server is down, `st.exception(exc)` dumps a full Python traceback. Expected: a user-friendly message like "Requirement Analysis stage failed — check that the Ollama server is running."
- **No download (UI)**: After a successful pipeline run, users must manually copy JSON from the UI. Expected: a "Download Results" button that exports the full output as a JSON file.

---

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- The pipeline MUST continue to execute all three agents sequentially and return a result dict with keys `requirement_analysis`, `scope_understanding`, and `solution_design`.
- The `requirement_agent` MUST continue to return a dict with keys `business_requirements`, `functional_requirements`, `users`, `entities`, `inputs`, and `outputs`, each a list of strings.
- The `scope_agent` MUST continue to return a dict with keys `in_scope`, `out_of_scope`, `assumptions`, and `dependencies`, each a list of strings.
- The `solution_agent` MUST continue to return a dict with keys `architecture` (containing `lwc`, `apex`, `flows`), `data_model`, and `integrations`.
- The Ollama fallback path MUST continue to work: when the LLM is unavailable or returns invalid JSON, `tool_impl.py` is called and returns a valid structured output without raising an unhandled exception.
- Mock mode MUST continue to authenticate with only username and password.
- Live mode MUST continue to require a security token.
- File upload MUST continue to parse and use the document text, with the temp file cleaned up after the run.
- The UI MUST continue to display all three result sections with their list fields and the raw JSON toggle.
- `format_output` in each agent's `formatter.py` MUST continue to validate through the Pydantic schema and return a plain dict via `model_dump()`.

**Scope:**
All inputs that do NOT involve the four defect categories (thin schemas, terse prompts, hardcoded fallbacks, absent UI features) must be completely unaffected. This includes:
- The pipeline orchestration logic in `core/pipeline.py`, `core/executor.py`, `core/planner.py`, `core/registry.py`
- The Pydantic schemas in each agent's `schema.py`
- The formatter logic in each agent's `formatter.py`
- The shared tools in `shared_tools/`
- The agent entry points in each agent's `agent.py`
- The folder structure — all files remain in their existing locations

---

## Hypothesized Root Cause

1. **Incomplete initial implementation of tool schemas**: The `tools.py` files were written as minimal stubs. The `input_schema` for `scope_agent` and `solution_agent` was left as `{"type": "object"}` without properties, likely because the tool definitions were scaffolded but not fully specified.

2. **Prompt files written as role labels, not instructions**: The `prompt.py` files describe the agent's role in one sentence but provide no output format, no domain context, and no edge-case handling. This is a common pattern when prompts are written before the output contract is fully defined.

3. **Fallback logic written as placeholder stubs**: The `tool_impl.py` files in `scope_agent` and `solution_agent` were written with hardcoded example data as placeholders. The `requirement_agent` fallback has no enrichment path for when keyword matching yields empty sections.

4. **UI built to MVP spec without feedback features**: The Streamlit UI was built to satisfy the minimum pipeline-execution requirement. Per-stage spinners, user-friendly error messages, download buttons, and a test-connection button were not included in the initial implementation.

---

## Correctness Properties

Property 1: Bug Condition — Enriched Schemas, Prompts, Fallbacks, and UI Feedback

_For any_ component where the bug condition holds (isBugCondition returns true), the fixed component SHALL satisfy the corresponding expected-behaviour clause: tool schemas SHALL include fully described properties and required arrays; prompts SHALL include role, output schema, domain context, and edge-case guidance; fallback functions SHALL derive output from actual input rather than returning hardcoded strings; and the UI SHALL display per-stage spinners, user-friendly error messages, a download button, and a test-connection button.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9, 2.10, 2.11, 2.12, 2.13, 2.14**

Property 2: Preservation — Pipeline Contracts and Existing UI Behaviour

_For any_ input where the bug condition does NOT hold (isBugCondition returns false), the fixed code SHALL produce the same result as the original code, preserving all pipeline output contracts, agent chaining behaviour, fallback invocation, mock/live mode behaviour, file upload handling, and UI result rendering.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10**

---

## Fix Implementation

### Changes Required

Assuming the root cause analysis is correct, the following targeted changes are required. No files outside the listed paths should be modified.

---

**File**: `multi_agent_salesforce/agents/requirement_agent/tools.py`

**Specific Changes**:
1. Add a `description` field to the `text` property in `input_schema`.
2. Add a `required` array containing `"text"`.
3. Add a `title` or `description` at the top-level `input_schema` to clarify the tool's purpose.

---

**File**: `multi_agent_salesforce/agents/scope_agent/tools.py`

**Specific Changes**:
1. Replace the empty `input_schema` with a schema containing a `requirement_output` property.
2. `requirement_output` must have `type: object` and nested `properties` describing `functional_requirements`, `business_requirements`, `users`, and `entities` (each as `array` of `string`).
3. Add a `required` array containing `"requirement_output"`.

---

**File**: `multi_agent_salesforce/agents/solution_agent/tools.py`

**Specific Changes**:
1. Replace the empty `input_schema` with a schema containing `scope_output` and `metadata` properties.
2. `scope_output` must have `type: object` with nested `properties` for `in_scope`, `out_of_scope`, `assumptions`, `dependencies`.
3. `metadata` must have `type: object` with nested `properties` for `objects` and `relationships`.
4. Add a `required` array containing `"scope_output"` and `"metadata"`.

---

**File**: `multi_agent_salesforce/agents/requirement_agent/prompt.py`

**Specific Changes**:
1. Expand the prompt to include: the agent's role as a Salesforce Business Analyst, the expected JSON output schema with field descriptions, Salesforce domain context (standard objects: Account, Contact, Opportunity, Case, Lead; common user roles: Sales Rep, Manager, Admin), instructions for handling ambiguous or incomplete requirements, and a reminder to return only valid JSON with no prose.

---

**File**: `multi_agent_salesforce/agents/scope_agent/prompt.py`

**Specific Changes**:
1. Expand the prompt to include: the agent's role as a Salesforce Functional Consultant, criteria for classifying items as in-scope vs out-of-scope in a Salesforce context, the expected JSON output schema, and instructions for deriving assumptions and dependencies from the requirement analysis output.

---

**File**: `multi_agent_salesforce/agents/solution_agent/prompt.py`

**Specific Changes**:
1. Expand the prompt to include: the agent's role as a Salesforce Technical Architect, decision criteria for choosing LWC vs Apex vs Flow (prefer Flow for declarative automation, Apex for complex server-side logic, LWC for custom UI), guidance on mapping scope items to Salesforce components, instructions for using metadata `objects` and `relationships` in data model recommendations, and the expected JSON output schema.

---

**File**: `multi_agent_salesforce/agents/requirement_agent/tool_impl.py`

**Specific Changes**:
1. After keyword matching, check if any section is empty.
2. If empty sections exist and the input text is non-trivial (more than one sentence), apply an enrichment fallback: score each sentence against each section's keyword set and assign it to the highest-scoring section.
3. Ensure no section is left empty when the input contains at least one non-trivial sentence.

---

**File**: `multi_agent_salesforce/agents/scope_agent/tool_impl.py`

**Specific Changes**:
1. Replace hardcoded `out_of_scope` list with a heuristic: collect all sentences from `business_requirements` and `functional_requirements` that were NOT included in `in_scope`, and use them as out-of-scope candidates. If none exist, generate generic but contextually relevant items based on the in-scope content.
2. Replace hardcoded `assumptions` with context-aware heuristics derived from the input (e.g., if "Lead" is in scope, assume "Sales Cloud is available").
3. Replace hardcoded `dependencies` with context-aware heuristics (e.g., if metadata objects are referenced, add "Salesforce org access with metadata visibility").

---

**File**: `multi_agent_salesforce/agents/solution_agent/tool_impl.py`

**Specific Changes**:
1. Replace hardcoded `architecture.lwc` list with names derived from in-scope items (e.g., for `"Create Lead record"` → `"LeadCreationForm"`).
2. Replace hardcoded `architecture.apex` list with names derived from in-scope items requiring server-side logic.
3. Replace hardcoded `architecture.flows` list with names derived from in-scope items suitable for declarative automation.
4. Preserve the existing `data_model` logic (already input-derived from `objects` and `relationships`).

---

**File**: `multi_agent_salesforce/ui/app.py`

**Specific Changes**:
1. Replace the single shared `status_placeholder` + `progress` bar with per-stage status indicators (spinner while active, checkmark when complete, neutral when pending).
2. Replace `st.exception(exc)` with a user-friendly error message that identifies the failed stage, plus an expandable `st.expander` containing the technical detail.
3. Add a "Download Results as JSON" button after a successful pipeline run that triggers a `st.download_button` with the full results dict serialised as JSON.
4. Add copy-to-clipboard buttons for each result section (using `st.code` with the section JSON or a clipboard JS component).
5. Add a "Test Connection" button in the sidebar that validates credentials against the selected mode and shows a success/failure indicator without running the full pipeline.

---

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the defects on the unfixed code, then verify the fix works correctly and preserves existing behaviour.

---

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bugs BEFORE implementing the fix. Confirm or refute the root cause analysis.

**Test Plan**: Write unit tests that call the current `tools.py`, `prompt.py`, and `tool_impl.py` implementations with representative inputs and assert the expected enriched behaviour. Run these tests on the UNFIXED code to observe failures.

**Test Cases**:
1. **Thin schema — scope_agent** (will fail on unfixed code): Assert that `TOOL_DEFINITIONS[0]["input_schema"]["properties"]` contains `"requirement_output"` with nested properties.
2. **Thin schema — solution_agent** (will fail on unfixed code): Assert that `TOOL_DEFINITIONS[0]["input_schema"]["properties"]` contains `"scope_output"` and `"metadata"`.
3. **Thin schema — requirement_agent** (will fail on unfixed code): Assert that `TOOL_DEFINITIONS[0]["input_schema"]["properties"]["text"]` has a `"description"` key and that `"required"` is present.
4. **Hardcoded fallback — scope_agent** (will fail on unfixed code): Call `derive_scope({"functional_requirements": ["Create Lead record"]})` and assert that `out_of_scope` does not contain `"Custom external billing engine implementation"`.
5. **Hardcoded fallback — solution_agent** (will fail on unfixed code): Call `build_solution_design({"in_scope": ["Create Lead"]}, {"objects": [], "relationships": []})` and assert that `architecture["lwc"]` does not contain `"Requirement Intake Console"`.
6. **Empty section fallback — requirement_agent** (will fail on unfixed code): Call `extract_requirement_sections("The platform should enable sales reps to track pipeline stages.")` and assert that `business_requirements` is not empty.
7. **Terse prompt — requirement_agent** (will fail on unfixed code): Assert that `len(SYSTEM_PROMPT.splitlines()) > 5` and that `"JSON"` appears in the prompt.

**Expected Counterexamples**:
- `scope_agent/tools.py` `input_schema` has no `properties` key.
- `solution_agent/tools.py` `input_schema` has no `properties` key.
- `derive_scope()` returns hardcoded strings unrelated to input.
- `build_solution_design()` returns hardcoded component names.
- `extract_requirement_sections()` returns empty `business_requirements` for non-trivial input.
- All three `SYSTEM_PROMPT` strings are fewer than 6 lines.

---

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed components produce the expected behaviour.

**Pseudocode:**
```
FOR ALL component WHERE isBugCondition(component) DO
  result := fixed_component(representative_input)
  ASSERT expectedBehavior(result)
END FOR
```

---

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed code produces the same result as the original code.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT original_function(input) = fixed_function(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain.
- It catches edge cases that manual unit tests might miss.
- It provides strong guarantees that output contracts are unchanged for all non-buggy inputs.

**Test Cases**:
1. **Pipeline output contract preservation**: Generate random requirement texts and assert the pipeline returns a dict with all required top-level keys.
2. **Requirement agent output shape preservation**: Generate random non-empty texts and assert `extract_requirement_sections` returns a dict with all six required keys, each a list.
3. **Scope agent output shape preservation**: Generate random requirement dicts and assert `derive_scope` returns a dict with all four required keys, each a list.
4. **Solution agent output shape preservation**: Generate random scope dicts and metadata dicts and assert `build_solution_design` returns a dict with `architecture`, `data_model`, and `integrations`.
5. **Formatter preservation**: Assert `format_output` continues to validate through Pydantic and return a plain dict for all valid payloads.

---

### Unit Tests

- Test each `tools.py` schema for presence of `properties`, `required`, and field `description` values.
- Test each `prompt.py` for minimum line count, presence of JSON output schema, and Salesforce domain keywords.
- Test `extract_requirement_sections` with inputs that previously produced empty sections; assert enrichment fallback populates them.
- Test `derive_scope` with a concrete `functional_requirements` list; assert `out_of_scope` is derived from input, not hardcoded.
- Test `build_solution_design` with a concrete `in_scope` list; assert component names are derived from scope items.
- Test UI `stage_callback` logic for correct per-stage status transitions.
- Test UI error handling path for user-friendly message format.

### Property-Based Tests

- Generate arbitrary non-empty requirement strings; assert `extract_requirement_sections` always returns a dict with six list-valued keys, none of which are `None`.
- Generate arbitrary `functional_requirements` lists; assert `derive_scope` always returns a dict with four list-valued keys.
- Generate arbitrary `in_scope` lists and `metadata` dicts; assert `build_solution_design` always returns a dict with `architecture.lwc`, `architecture.apex`, `architecture.flows`, `data_model`, and `integrations` as lists.
- Generate arbitrary valid payload dicts; assert `format_output` always returns a plain dict matching the Pydantic schema.

### Integration Tests

- Run the full pipeline in mock mode with a representative requirement text; assert all three result sections are present and non-empty.
- Run the full pipeline in mock mode with a requirement text that contains no trigger keywords; assert no section is empty (enrichment fallback activated).
- Run the full pipeline in mock mode and assert the UI download button is rendered after completion.
- Simulate a pipeline stage failure and assert the UI displays a user-friendly error message, not a raw traceback.
