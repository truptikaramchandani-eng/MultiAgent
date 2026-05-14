"""Unit tests for scope_agent/tool_impl.py — task 5.4.

Validates that derive_scope produces input-derived output rather than
hardcoded strings, and that assumptions/dependencies follow context-aware
heuristics.
"""
from __future__ import annotations

import pytest

from agents.scope_agent.tool_impl import derive_scope

EXPECTED_KEYS = {"in_scope", "out_of_scope", "assumptions", "dependencies"}

# Representative input used across multiple tests
LEAD_INPUT = {
    "functional_requirements": ["Create Lead record", "Convert Lead to Opportunity"],
    "business_requirements": ["Improve lead conversion rate"],
}


# ---------------------------------------------------------------------------
# 1. out_of_scope does NOT contain hardcoded billing engine string
# ---------------------------------------------------------------------------

class TestNoHardcodedOutOfScope:
    def test_no_billing_engine_string(self):
        result = derive_scope(LEAD_INPUT)
        for item in result["out_of_scope"]:
            assert "Custom external billing engine implementation" not in item, (
                f"Hardcoded billing engine string found in out_of_scope: {item!r}"
            )

    def test_no_legacy_data_migration_string(self):
        result = derive_scope(LEAD_INPUT)
        for item in result["out_of_scope"]:
            assert "Legacy data migration execution" not in item, (
                f"Hardcoded legacy migration string found in out_of_scope: {item!r}"
            )

    def test_no_billing_engine_for_empty_input(self):
        result = derive_scope({"functional_requirements": [], "business_requirements": []})
        for item in result["out_of_scope"]:
            assert "Custom external billing engine implementation" not in item

    def test_no_legacy_migration_for_empty_input(self):
        result = derive_scope({"functional_requirements": [], "business_requirements": []})
        for item in result["out_of_scope"]:
            assert "Legacy data migration execution" not in item


# ---------------------------------------------------------------------------
# 3. out_of_scope is derived from input (business_requirements not in in_scope)
# ---------------------------------------------------------------------------

class TestOutOfScopeDerivedFromInput:
    def test_out_of_scope_not_empty(self):
        result = derive_scope(LEAD_INPUT)
        assert len(result["out_of_scope"]) > 0

    def test_out_of_scope_derived_from_business_requirements(self):
        """business_requirements items not in in_scope should appear in out_of_scope,
        OR contextually relevant items should be generated — not hardcoded strings.
        """
        result = derive_scope(LEAD_INPUT)
        # "Improve lead conversion rate" is in business_requirements but not in
        # functional_requirements (which become in_scope), so it should appear
        # in out_of_scope as a candidate.
        out_of_scope_text = " ".join(result["out_of_scope"]).lower()
        # Either the business requirement appears directly, or contextual items
        # referencing "lead" or "conversion" are present (not hardcoded unrelated strings)
        has_relevant_content = (
            "improve lead conversion rate" in out_of_scope_text
            or "lead" in out_of_scope_text
            or "conversion" in out_of_scope_text
        )
        assert has_relevant_content, (
            f"out_of_scope does not appear to be derived from input. Got: {result['out_of_scope']}"
        )


# ---------------------------------------------------------------------------
# 4. assumptions contains Sales Cloud assumption when "lead" in input
# ---------------------------------------------------------------------------

class TestAssumptions:
    def test_sales_cloud_assumption_when_lead_in_input(self):
        result = derive_scope(LEAD_INPUT)
        assumptions_text = " ".join(result["assumptions"])
        assert "Sales Cloud is licensed and available" in assumptions_text, (
            f"Expected 'Sales Cloud is licensed and available' in assumptions. Got: {result['assumptions']}"
        )

    # ---------------------------------------------------------------------------
    # 5. assumptions always contains sandbox assumption
    # ---------------------------------------------------------------------------

    def test_sandbox_assumption_always_present(self):
        result = derive_scope(LEAD_INPUT)
        assumptions_text = " ".join(result["assumptions"])
        assert "sandbox" in assumptions_text.lower(), (
            f"Expected sandbox assumption in assumptions. Got: {result['assumptions']}"
        )

    def test_sandbox_assumption_present_for_empty_input(self):
        result = derive_scope({"functional_requirements": [], "business_requirements": []})
        assumptions_text = " ".join(result["assumptions"])
        assert "sandbox" in assumptions_text.lower(), (
            f"Expected sandbox assumption even for empty input. Got: {result['assumptions']}"
        )

    def test_sandbox_assumption_present_for_non_lead_input(self):
        result = derive_scope({
            "functional_requirements": ["Generate monthly report"],
            "business_requirements": ["Improve reporting accuracy"],
        })
        assumptions_text = " ".join(result["assumptions"])
        assert "sandbox" in assumptions_text.lower()


# ---------------------------------------------------------------------------
# 6. dependencies contains org access when entities are provided
# ---------------------------------------------------------------------------

class TestDependencies:
    def test_org_access_dependency_when_entities_provided(self):
        result = derive_scope({
            "functional_requirements": ["Create Lead record"],
            "business_requirements": [],
            "entities": ["Lead", "Opportunity"],
        })
        deps_text = " ".join(result["dependencies"])
        assert "Salesforce org access with metadata visibility" in deps_text, (
            f"Expected org access dependency when entities provided. Got: {result['dependencies']}"
        )

    def test_org_access_dependency_when_lead_keyword_in_requirements(self):
        """Even without explicit entities, 'lead' keyword in requirements triggers org access dep."""
        result = derive_scope(LEAD_INPUT)
        deps_text = " ".join(result["dependencies"])
        assert "Salesforce org access with metadata visibility" in deps_text, (
            f"Expected org access dependency for lead-related input. Got: {result['dependencies']}"
        )


# ---------------------------------------------------------------------------
# 7. Output has exactly four keys
# ---------------------------------------------------------------------------

class TestOutputShape:
    def test_exactly_four_keys(self):
        result = derive_scope(LEAD_INPUT)
        assert set(result.keys()) == EXPECTED_KEYS, (
            f"Expected exactly {EXPECTED_KEYS}, got {set(result.keys())}"
        )

    def test_exactly_four_keys_for_empty_input(self):
        result = derive_scope({"functional_requirements": [], "business_requirements": []})
        assert set(result.keys()) == EXPECTED_KEYS

    # ---------------------------------------------------------------------------
    # 8. All values are lists
    # ---------------------------------------------------------------------------

    def test_all_values_are_lists(self):
        result = derive_scope(LEAD_INPUT)
        for key in EXPECTED_KEYS:
            assert isinstance(result[key], list), f"Key '{key}' is not a list"

    def test_all_values_are_lists_for_empty_input(self):
        result = derive_scope({"functional_requirements": [], "business_requirements": []})
        for key in EXPECTED_KEYS:
            assert isinstance(result[key], list), f"Key '{key}' is not a list for empty input"
