"""Property-based tests for output shape preservation — task 5.6.

Uses hypothesis to verify that the three core tool_impl functions always
return dicts with the correct keys and list-valued fields, regardless of input.

Validates: Requirements 3.2, 3.3, 3.4
"""
from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from agents.requirement_agent.tool_impl import extract_requirement_sections
from agents.scope_agent.tool_impl import derive_scope
from agents.solution_agent.tool_impl import build_solution_design

# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

# Non-empty text strings (at least 1 character, printable ASCII + spaces)
non_empty_text = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs"), whitelist_characters=".,!?-_()"),
    min_size=1,
    max_size=500,
)

# Lists of strings (0–10 items, each 0–100 chars)
list_of_strings = st.lists(
    st.text(min_size=0, max_size=100),
    min_size=0,
    max_size=10,
)

# Non-empty lists of strings
non_empty_list_of_strings = st.lists(
    st.text(min_size=1, max_size=100),
    min_size=1,
    max_size=10,
)


# ---------------------------------------------------------------------------
# Property 1: extract_requirement_sections always returns six list-valued keys
# Validates: Requirements 3.2
# ---------------------------------------------------------------------------

REQUIREMENT_KEYS = {
    "business_requirements",
    "functional_requirements",
    "users",
    "entities",
    "inputs",
    "outputs",
}


@given(text=non_empty_text)
@settings(max_examples=50)
def test_extract_requirement_sections_always_returns_six_keys(text):
    """**Validates: Requirements 3.2**

    For any non-empty string input, extract_requirement_sections must return
    a dict with exactly six list-valued keys, none of which are None.
    """
    result = extract_requirement_sections(text)

    assert isinstance(result, dict), "Result must be a dict"
    assert set(result.keys()) == REQUIREMENT_KEYS, (
        f"Expected keys {REQUIREMENT_KEYS}, got {set(result.keys())}"
    )
    for key in REQUIREMENT_KEYS:
        assert result[key] is not None, f"Key '{key}' must not be None"
        assert isinstance(result[key], list), f"Key '{key}' must be a list, got {type(result[key])}"


# ---------------------------------------------------------------------------
# Property 2: derive_scope always returns four list-valued keys
# Validates: Requirements 3.3
# ---------------------------------------------------------------------------

SCOPE_KEYS = {"in_scope", "out_of_scope", "assumptions", "dependencies"}


@given(
    functional_requirements=list_of_strings,
    business_requirements=list_of_strings,
)
@settings(max_examples=50)
def test_derive_scope_always_returns_four_keys(functional_requirements, business_requirements):
    """**Validates: Requirements 3.3**

    For any dict with functional_requirements as a list of strings,
    derive_scope must return a dict with exactly four list-valued keys.
    """
    requirement_output = {
        "functional_requirements": functional_requirements,
        "business_requirements": business_requirements,
    }
    result = derive_scope(requirement_output)

    assert isinstance(result, dict), "Result must be a dict"
    assert set(result.keys()) == SCOPE_KEYS, (
        f"Expected keys {SCOPE_KEYS}, got {set(result.keys())}"
    )
    for key in SCOPE_KEYS:
        assert result[key] is not None, f"Key '{key}' must not be None"
        assert isinstance(result[key], list), f"Key '{key}' must be a list, got {type(result[key])}"


# ---------------------------------------------------------------------------
# Property 3: build_solution_design always returns correct shape
# Validates: Requirements 3.4
# ---------------------------------------------------------------------------

@given(
    in_scope=list_of_strings,
    objects=list_of_strings,
    relationships=list_of_strings,
)
@settings(max_examples=50)
def test_build_solution_design_always_returns_correct_shape(in_scope, objects, relationships):
    """**Validates: Requirements 3.4**

    For any dict with in_scope as a list of strings and arbitrary metadata
    dicts with objects and relationships as lists of strings, build_solution_design
    must return a dict with architecture (containing lwc, apex, flows as lists),
    data_model (list), and integrations (list).
    """
    scope_output = {"in_scope": in_scope}
    metadata = {"objects": objects, "relationships": relationships}

    result = build_solution_design(scope_output, metadata)

    assert isinstance(result, dict), "Result must be a dict"
    assert "architecture" in result, "Result must have 'architecture' key"
    assert "data_model" in result, "Result must have 'data_model' key"
    assert "integrations" in result, "Result must have 'integrations' key"

    arch = result["architecture"]
    assert isinstance(arch, dict), "'architecture' must be a dict"
    assert "lwc" in arch, "'architecture' must have 'lwc' key"
    assert "apex" in arch, "'architecture' must have 'apex' key"
    assert "flows" in arch, "'architecture' must have 'flows' key"

    assert isinstance(arch["lwc"], list), "'architecture.lwc' must be a list"
    assert isinstance(arch["apex"], list), "'architecture.apex' must be a list"
    assert isinstance(arch["flows"], list), "'architecture.flows' must be a list"

    assert isinstance(result["data_model"], list), "'data_model' must be a list"
    assert isinstance(result["integrations"], list), "'integrations' must be a list"

    # All architecture lists must be non-empty (fallback ensures this)
    assert len(arch["lwc"]) >= 1, "'architecture.lwc' must not be empty"
    assert len(arch["apex"]) >= 1, "'architecture.apex' must not be empty"
    assert len(arch["flows"]) >= 1, "'architecture.flows' must not be empty"
