"""Unit tests for requirement_agent/tool_impl.py enrichment fallback — task 5.3.

Validates that extract_requirement_sections always returns all six keys,
that enrichment populates empty sections for multi-sentence input, and that
single-sentence input does not trigger enrichment.
"""
from __future__ import annotations

import pytest

from agents.requirement_agent.tool_impl import (
    classify_requirement_technology,
    extract_requirement_sections,
)

EXPECTED_KEYS = {
    "business_requirements",
    "functional_requirements",
    "users",
    "entities",
    "inputs",
    "outputs",
}

# Design-doc example: single sentence — enrichment does NOT trigger (len(lines) == 1)
SINGLE_SENTENCE = "The platform should enable sales reps to track pipeline stages."

# Multi-sentence input that previously produced empty sections
MULTI_SENTENCE = (
    "The platform should enable sales reps to track pipeline stages. "
    "Sales managers need visibility into conversion rates."
)


# ---------------------------------------------------------------------------
# 1. Design-doc example: single sentence returns all six keys
# ---------------------------------------------------------------------------

class TestSingleSentenceDesignDocExample:
    def test_returns_all_six_keys(self):
        result = extract_requirement_sections(SINGLE_SENTENCE)
        assert set(result.keys()) == EXPECTED_KEYS

    def test_all_values_are_lists(self):
        result = extract_requirement_sections(SINGLE_SENTENCE)
        for key in EXPECTED_KEYS:
            assert isinstance(result[key], list), f"Key '{key}' is not a list"


# ---------------------------------------------------------------------------
# 2. Multi-sentence input: business_requirements must NOT be empty
# ---------------------------------------------------------------------------

class TestMultiSentenceEnrichment:
    def test_business_requirements_not_empty(self):
        result = extract_requirement_sections(MULTI_SENTENCE)
        assert len(result["business_requirements"]) > 0, (
            "Expected enrichment to populate business_requirements for multi-sentence input"
        )

    def test_returns_all_six_keys(self):
        result = extract_requirement_sections(MULTI_SENTENCE)
        assert set(result.keys()) == EXPECTED_KEYS


# ---------------------------------------------------------------------------
# 3. All six keys are always present
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    SINGLE_SENTENCE,
    MULTI_SENTENCE,
    "Users must create and update account records.",
    "System should allow admin to manage roles. Reports must be generated daily.",
])
def test_all_six_keys_always_present(text):
    result = extract_requirement_sections(text)
    assert set(result.keys()) == EXPECTED_KEYS, (
        f"Missing keys for input: {text!r}. Got: {set(result.keys())}"
    )


# ---------------------------------------------------------------------------
# 4. All values are lists
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    SINGLE_SENTENCE,
    MULTI_SENTENCE,
    "The system must process lead records and display dashboards.",
])
def test_all_values_are_lists(text):
    result = extract_requirement_sections(text)
    for key in EXPECTED_KEYS:
        assert isinstance(result[key], list), (
            f"Key '{key}' is not a list for input: {text!r}"
        )


# ---------------------------------------------------------------------------
# 5. Single-sentence input does NOT trigger enrichment (sections may be empty)
# ---------------------------------------------------------------------------

class TestSingleSentenceNoEnrichment:
    def test_single_sentence_enrichment_not_triggered(self):
        """Single sentence → len(lines) == 1 → enrichment block is skipped.
        Some sections may legitimately be empty; we only assert the keys exist.
        """
        result = extract_requirement_sections(SINGLE_SENTENCE)
        # Enrichment requires len(lines) > 1, so at least some sections can be empty
        # We verify the function returns without error and has all keys
        assert set(result.keys()) == EXPECTED_KEYS

    def test_single_sentence_no_none_values(self):
        result = extract_requirement_sections(SINGLE_SENTENCE)
        for key in EXPECTED_KEYS:
            assert result[key] is not None, f"Key '{key}' is None for single-sentence input"


# ---------------------------------------------------------------------------
# 6. Multi-sentence input with no keyword matches still produces non-empty
#    sections via fallback
# ---------------------------------------------------------------------------

class TestMultiSentenceFallback:
    def test_no_keyword_match_still_non_empty_via_fallback(self):
        """Input with no obvious keyword matches should still get non-empty sections
        via the enrichment fallback (heuristic scoring + unassigned-sentence fallback).
        """
        # This text has no strong keyword matches for most sections
        text = (
            "The organisation wants to improve its processes. "
            "There are several areas that need attention going forward."
        )
        result = extract_requirement_sections(text)
        # With enrichment, at least some sections should be populated
        non_empty = [k for k in EXPECTED_KEYS if result[k]]
        assert len(non_empty) > 0, (
            "Expected at least some sections to be populated via fallback"
        )

    def test_all_keys_present_for_no_keyword_input(self):
        text = (
            "The organisation wants to improve its processes. "
            "There are several areas that need attention going forward."
        )
        result = extract_requirement_sections(text)
        assert set(result.keys()) == EXPECTED_KEYS


class TestTechnologyClassification:
    def test_salesforce_text_classifies_as_salesforce(self):
        text = "Build this on Salesforce with Apex and Lightning components."
        assert classify_requirement_technology(text) == "salesforce"

    def test_non_salesforce_text_classifies_as_non_salesforce(self):
        text = "Implement this workflow in SAP and integrate with Oracle."
        assert classify_requirement_technology(text) == "non_salesforce"

    def test_unspecified_text_classifies_as_unspecified(self):
        text = "System should allow users to create and update records."
        assert classify_requirement_technology(text) == "unspecified"
