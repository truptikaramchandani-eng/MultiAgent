"""Unit tests for enriched tool schemas — task 5.1.

Validates that all three agents' TOOL_DEFINITIONS[0]["input_schema"] contain
fully described properties and required arrays.
"""
from __future__ import annotations

import pytest

from agents.requirement_agent.tools import TOOL_DEFINITIONS as REQ_TOOL_DEFS
from agents.scope_agent.tools import TOOL_DEFINITIONS as SCOPE_TOOL_DEFS
from agents.solution_agent.tools import TOOL_DEFINITIONS as SOL_TOOL_DEFS


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _schema(tool_defs):
    return tool_defs[0]["input_schema"]


# ---------------------------------------------------------------------------
# requirement_agent schema
# ---------------------------------------------------------------------------

class TestRequirementAgentSchema:
    def test_properties_key_exists(self):
        schema = _schema(REQ_TOOL_DEFS)
        assert "properties" in schema

    def test_properties_is_non_empty(self):
        schema = _schema(REQ_TOOL_DEFS)
        assert len(schema["properties"]) > 0

    def test_required_array_exists(self):
        schema = _schema(REQ_TOOL_DEFS)
        assert "required" in schema

    def test_required_array_is_non_empty(self):
        schema = _schema(REQ_TOOL_DEFS)
        assert len(schema["required"]) > 0

    def test_text_property_has_description(self):
        schema = _schema(REQ_TOOL_DEFS)
        desc = schema["properties"]["text"].get("description", "")
        assert isinstance(desc, str) and len(desc) > 0


# ---------------------------------------------------------------------------
# scope_agent schema
# ---------------------------------------------------------------------------

class TestScopeAgentSchema:
    def test_properties_key_exists(self):
        schema = _schema(SCOPE_TOOL_DEFS)
        assert "properties" in schema

    def test_properties_is_non_empty(self):
        schema = _schema(SCOPE_TOOL_DEFS)
        assert len(schema["properties"]) > 0

    def test_required_array_exists(self):
        schema = _schema(SCOPE_TOOL_DEFS)
        assert "required" in schema

    def test_required_array_is_non_empty(self):
        schema = _schema(SCOPE_TOOL_DEFS)
        assert len(schema["required"]) > 0

    def test_requirement_output_has_nested_properties(self):
        schema = _schema(SCOPE_TOOL_DEFS)
        req_out_props = schema["properties"]["requirement_output"]["properties"]
        for key in ("functional_requirements", "business_requirements", "users", "entities"):
            assert key in req_out_props, f"Missing key '{key}' in requirement_output.properties"

    def test_requirement_output_nested_properties_have_descriptions(self):
        schema = _schema(SCOPE_TOOL_DEFS)
        req_out_props = schema["properties"]["requirement_output"]["properties"]
        for key in ("functional_requirements", "business_requirements", "users", "entities"):
            desc = req_out_props[key].get("description", "")
            assert isinstance(desc, str) and len(desc) > 0, (
                f"Property '{key}' in requirement_output is missing a description"
            )


# ---------------------------------------------------------------------------
# solution_agent schema
# ---------------------------------------------------------------------------

class TestSolutionAgentSchema:
    def test_properties_key_exists(self):
        schema = _schema(SOL_TOOL_DEFS)
        assert "properties" in schema

    def test_properties_is_non_empty(self):
        schema = _schema(SOL_TOOL_DEFS)
        assert len(schema["properties"]) > 0

    def test_required_array_exists(self):
        schema = _schema(SOL_TOOL_DEFS)
        assert "required" in schema

    def test_required_array_is_non_empty(self):
        schema = _schema(SOL_TOOL_DEFS)
        assert len(schema["required"]) > 0

    def test_scope_output_has_nested_properties(self):
        schema = _schema(SOL_TOOL_DEFS)
        scope_props = schema["properties"]["scope_output"]["properties"]
        for key in ("in_scope", "out_of_scope", "assumptions", "dependencies"):
            assert key in scope_props, f"Missing key '{key}' in scope_output.properties"

    def test_metadata_has_nested_properties(self):
        schema = _schema(SOL_TOOL_DEFS)
        meta_props = schema["properties"]["metadata"]["properties"]
        for key in ("objects", "relationships"):
            assert key in meta_props, f"Missing key '{key}' in metadata.properties"
