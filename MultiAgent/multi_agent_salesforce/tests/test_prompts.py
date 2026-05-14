"""Unit tests for expanded agent prompts — task 5.2.

Validates that all three agents' SYSTEM_PROMPT strings are sufficiently detailed,
contain JSON output format reminders, and include Salesforce domain keywords.
"""
from __future__ import annotations

import pytest

from agents.requirement_agent.prompt import SYSTEM_PROMPT as REQ_PROMPT
from agents.scope_agent.prompt import SYSTEM_PROMPT as SCOPE_PROMPT
from agents.solution_agent.prompt import SYSTEM_PROMPT as SOL_PROMPT

SALESFORCE_KEYWORDS = {"Salesforce", "Lead", "Account", "Opportunity", "Apex", "Flow", "LWC"}


def _has_salesforce_keyword(prompt: str) -> bool:
    return any(kw in prompt for kw in SALESFORCE_KEYWORDS)


# ---------------------------------------------------------------------------
# requirement_agent prompt
# ---------------------------------------------------------------------------

class TestRequirementAgentPrompt:
    def test_line_count_greater_than_10(self):
        lines = REQ_PROMPT.splitlines()
        assert len(lines) > 10, f"Expected > 10 lines, got {len(lines)}"

    def test_json_appears_in_prompt(self):
        assert "JSON" in REQ_PROMPT, "Expected 'JSON' to appear in requirement_agent SYSTEM_PROMPT"

    def test_salesforce_domain_keyword_present(self):
        assert _has_salesforce_keyword(REQ_PROMPT), (
            f"Expected at least one of {SALESFORCE_KEYWORDS} in requirement_agent SYSTEM_PROMPT"
        )

    def test_business_requirements_appears_in_prompt(self):
        assert "business_requirements" in REQ_PROMPT, (
            "Expected 'business_requirements' in requirement_agent SYSTEM_PROMPT"
        )

    def test_functional_requirements_appears_in_prompt(self):
        assert "functional_requirements" in REQ_PROMPT, (
            "Expected 'functional_requirements' in requirement_agent SYSTEM_PROMPT"
        )


# ---------------------------------------------------------------------------
# scope_agent prompt
# ---------------------------------------------------------------------------

class TestScopeAgentPrompt:
    def test_line_count_greater_than_10(self):
        lines = SCOPE_PROMPT.splitlines()
        assert len(lines) > 10, f"Expected > 10 lines, got {len(lines)}"

    def test_json_appears_in_prompt(self):
        assert "JSON" in SCOPE_PROMPT, "Expected 'JSON' to appear in scope_agent SYSTEM_PROMPT"

    def test_salesforce_domain_keyword_present(self):
        assert _has_salesforce_keyword(SCOPE_PROMPT), (
            f"Expected at least one of {SALESFORCE_KEYWORDS} in scope_agent SYSTEM_PROMPT"
        )

    def test_in_scope_appears_in_prompt(self):
        assert "in_scope" in SCOPE_PROMPT, (
            "Expected 'in_scope' in scope_agent SYSTEM_PROMPT"
        )

    def test_out_of_scope_appears_in_prompt(self):
        assert "out_of_scope" in SCOPE_PROMPT, (
            "Expected 'out_of_scope' in scope_agent SYSTEM_PROMPT"
        )


# ---------------------------------------------------------------------------
# solution_agent prompt
# ---------------------------------------------------------------------------

class TestSolutionAgentPrompt:
    def test_line_count_greater_than_10(self):
        lines = SOL_PROMPT.splitlines()
        assert len(lines) > 10, f"Expected > 10 lines, got {len(lines)}"

    def test_json_appears_in_prompt(self):
        assert "JSON" in SOL_PROMPT, "Expected 'JSON' to appear in solution_agent SYSTEM_PROMPT"

    def test_salesforce_domain_keyword_present(self):
        assert _has_salesforce_keyword(SOL_PROMPT), (
            f"Expected at least one of {SALESFORCE_KEYWORDS} in solution_agent SYSTEM_PROMPT"
        )

    def test_lwc_appears_in_prompt(self):
        assert "lwc" in SOL_PROMPT.lower(), (
            "Expected 'lwc' or 'LWC' in solution_agent SYSTEM_PROMPT"
        )

    def test_apex_appears_in_prompt(self):
        assert "apex" in SOL_PROMPT.lower(), (
            "Expected 'apex' or 'Apex' in solution_agent SYSTEM_PROMPT"
        )

    def test_flow_appears_in_prompt(self):
        assert "flow" in SOL_PROMPT.lower(), (
            "Expected 'flow' or 'Flow' in solution_agent SYSTEM_PROMPT"
        )
