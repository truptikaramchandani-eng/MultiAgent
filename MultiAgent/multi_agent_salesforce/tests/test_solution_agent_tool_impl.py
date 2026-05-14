"""Unit tests for solution_agent/tool_impl.py — task 3.3.

Verifies that build_solution_design derives LWC, Apex, and Flow component
names from actual in_scope items rather than returning hardcoded generic names.
"""
from __future__ import annotations

import pytest

from agents.solution_agent.tool_impl import build_solution_design


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

EMPTY_METADATA: dict = {"objects": [], "relationships": []}


def _component_name(entry: str) -> str:
    """Extract the PascalCase component name from a 'Name: description' entry."""
    return entry.split(":")[0].strip()


# ---------------------------------------------------------------------------
# Output contract
# ---------------------------------------------------------------------------

class TestOutputContract:
    def test_returns_required_top_level_keys(self):
        result = build_solution_design({"in_scope": ["Create Lead record"]}, EMPTY_METADATA)
        assert set(result.keys()) == {"architecture", "data_model", "integrations"}

    def test_architecture_has_lwc_apex_flows(self):
        result = build_solution_design({"in_scope": ["Create Lead record"]}, EMPTY_METADATA)
        assert set(result["architecture"].keys()) == {"lwc", "apex", "flows"}

    def test_all_architecture_values_are_lists(self):
        result = build_solution_design({"in_scope": ["Create Lead record"]}, EMPTY_METADATA)
        arch = result["architecture"]
        assert isinstance(arch["lwc"], list)
        assert isinstance(arch["apex"], list)
        assert isinstance(arch["flows"], list)

    def test_data_model_and_integrations_are_lists(self):
        result = build_solution_design({"in_scope": []}, EMPTY_METADATA)
        assert isinstance(result["data_model"], list)
        assert isinstance(result["integrations"], list)


# ---------------------------------------------------------------------------
# No hardcoded names
# ---------------------------------------------------------------------------

HARDCODED_LWC = {"Requirement Intake Console", "Scope Review Workspace", "Solution Summary Dashboard"}
HARDCODED_APEX = {"PipelineOrchestratorService", "RequirementParserService", "MetadataAlignmentService"}
HARDCODED_FLOWS = {"IntakeApprovalFlow", "ScopeValidationFlow", "SolutionPublicationFlow"}


class TestNoHardcodedNames:
    def test_lwc_not_hardcoded(self):
        result = build_solution_design({"in_scope": ["Create Lead record"]}, EMPTY_METADATA)
        for name in result["architecture"]["lwc"]:
            assert name not in HARDCODED_LWC, f"Hardcoded LWC name found: {name}"

    def test_apex_not_hardcoded(self):
        result = build_solution_design({"in_scope": ["Process Lead data"]}, EMPTY_METADATA)
        for name in result["architecture"]["apex"]:
            assert name not in HARDCODED_APEX, f"Hardcoded Apex name found: {name}"

    def test_flows_not_hardcoded(self):
        result = build_solution_design({"in_scope": ["Send notification to manager"]}, EMPTY_METADATA)
        for name in result["architecture"]["flows"]:
            assert name not in HARDCODED_FLOWS, f"Hardcoded Flow name found: {name}"


# ---------------------------------------------------------------------------
# LWC derivation
# ---------------------------------------------------------------------------

class TestLWCDerivation:
    @pytest.mark.parametrize("item,expected_fragment", [
        ("Create Lead record", "Lead"),
        ("Display pipeline dashboard", "Pipeline"),
        ("Show opportunity view", "Opportunity"),
        ("Intake form for cases", "Intake"),
    ])
    def test_lwc_name_contains_key_noun(self, item, expected_fragment):
        result = build_solution_design({"in_scope": [item]}, EMPTY_METADATA)
        lwc = result["architecture"]["lwc"]
        assert any(expected_fragment in name for name in lwc), (
            f"Expected '{expected_fragment}' in LWC names {lwc} for item '{item}'"
        )

    def test_lwc_name_is_pascal_case(self):
        result = build_solution_design({"in_scope": ["Create Lead record"]}, EMPTY_METADATA)
        for entry in result["architecture"]["lwc"]:
            name = _component_name(entry)
            assert name[0].isupper(), f"LWC name '{name}' is not PascalCase"
            assert " " not in name, f"LWC name '{name}' contains spaces"

    def test_create_item_routed_to_lwc(self):
        result = build_solution_design({"in_scope": ["Create Contact form"]}, EMPTY_METADATA)
        lwc = result["architecture"]["lwc"]
        assert len(lwc) >= 1

    def test_display_item_routed_to_lwc(self):
        result = build_solution_design({"in_scope": ["Display account dashboard"]}, EMPTY_METADATA)
        lwc = result["architecture"]["lwc"]
        assert len(lwc) >= 1


# ---------------------------------------------------------------------------
# Apex derivation
# ---------------------------------------------------------------------------

class TestApexDerivation:
    @pytest.mark.parametrize("item,expected_fragment", [
        ("Convert Lead to Opportunity", "Lead"),
        ("Process bulk account updates", "Process"),
        ("Validate opportunity data", "Validate"),
        ("Calculate commission service", "Calculate"),
    ])
    def test_apex_name_contains_key_noun(self, item, expected_fragment):
        result = build_solution_design({"in_scope": [item]}, EMPTY_METADATA)
        apex = result["architecture"]["apex"]
        assert any(expected_fragment in name for name in apex), (
            f"Expected '{expected_fragment}' in Apex names {apex} for item '{item}'"
        )

    def test_apex_name_is_pascal_case(self):
        result = build_solution_design({"in_scope": ["Process Lead data"]}, EMPTY_METADATA)
        for entry in result["architecture"]["apex"]:
            name = _component_name(entry)
            assert name[0].isupper(), f"Apex name '{name}' is not PascalCase"
            assert " " not in name, f"Apex name '{name}' contains spaces"

    def test_convert_item_routed_to_apex(self):
        result = build_solution_design({"in_scope": ["Convert Lead to Opportunity"]}, EMPTY_METADATA)
        apex = result["architecture"]["apex"]
        assert len(apex) >= 1

    def test_apex_name_ends_with_service_or_handler_or_trigger(self):
        result = build_solution_design({"in_scope": ["Process Lead data"]}, EMPTY_METADATA)
        apex = result["architecture"]["apex"]
        valid_suffixes = ("Service", "Handler", "Trigger")
        for entry in apex:
            name = _component_name(entry)
            assert any(name.endswith(s) for s in valid_suffixes), (
                f"Apex name '{name}' does not end with a valid suffix"
            )


# ---------------------------------------------------------------------------
# Flow derivation
# ---------------------------------------------------------------------------

class TestFlowDerivation:
    @pytest.mark.parametrize("item,expected_fragment", [
        ("Send notification to manager", "Notification"),
        ("Approval workflow for leads", "Approval"),
        ("Assign leads to territory", "Assign"),
        ("Route cases to support queue", "Route"),
    ])
    def test_flow_name_contains_key_noun(self, item, expected_fragment):
        result = build_solution_design({"in_scope": [item]}, EMPTY_METADATA)
        flows = result["architecture"]["flows"]
        assert any(expected_fragment in name for name in flows), (
            f"Expected '{expected_fragment}' in Flow names {flows} for item '{item}'"
        )

    def test_flow_name_ends_with_flow(self):
        result = build_solution_design({"in_scope": ["Send notification to manager"]}, EMPTY_METADATA)
        for entry in result["architecture"]["flows"]:
            name = _component_name(entry)
            assert name.endswith("Flow"), f"Flow name '{name}' does not end with 'Flow'"

    def test_flow_name_is_pascal_case(self):
        result = build_solution_design({"in_scope": ["Send notification to manager"]}, EMPTY_METADATA)
        for entry in result["architecture"]["flows"]:
            name = _component_name(entry)
            assert name[0].isupper(), f"Flow name '{name}' is not PascalCase"
            assert " " not in name, f"Flow name '{name}' contains spaces"


# ---------------------------------------------------------------------------
# Empty in_scope fallback
# ---------------------------------------------------------------------------

class TestEmptyInScopeFallback:
    def test_empty_in_scope_returns_non_empty_lists(self):
        result = build_solution_design({"in_scope": []}, EMPTY_METADATA)
        arch = result["architecture"]
        assert len(arch["lwc"]) >= 1
        assert len(arch["apex"]) >= 1
        assert len(arch["flows"]) >= 1

    def test_empty_in_scope_fallback_not_hardcoded_originals(self):
        result = build_solution_design({"in_scope": []}, EMPTY_METADATA)
        arch = result["architecture"]
        for name in arch["lwc"]:
            assert name not in HARDCODED_LWC
        for name in arch["apex"]:
            assert name not in HARDCODED_APEX
        for name in arch["flows"]:
            assert name not in HARDCODED_FLOWS

    def test_empty_in_scope_fallback_names_are_pascal_case(self):
        result = build_solution_design({"in_scope": []}, EMPTY_METADATA)
        arch = result["architecture"]
        for key in ("lwc", "apex", "flows"):
            for entry in arch[key]:
                name = _component_name(entry)
                assert name[0].isupper(), f"Fallback name '{name}' is not PascalCase"
                assert " " not in name, f"Fallback name '{name}' contains spaces"


# ---------------------------------------------------------------------------
# Data model preservation
# ---------------------------------------------------------------------------

class TestDataModelPreservation:
    def test_objects_included_in_data_model(self):
        metadata = {"objects": ["Lead", "Opportunity"], "relationships": []}
        result = build_solution_design({"in_scope": []}, metadata)
        dm = result["data_model"]
        assert any("Lead" in entry for entry in dm)
        assert any("Opportunity" in entry for entry in dm)

    def test_relationships_included_in_data_model(self):
        metadata = {"objects": ["Lead"], "relationships": ["Lead -> Opportunity"]}
        result = build_solution_design({"in_scope": []}, metadata)
        dm = result["data_model"]
        assert any("Lead -> Opportunity" in entry for entry in dm), (
            f"Expected relationship text in data_model. Got: {dm}"
        )

    def test_empty_objects_uses_default_account_contact(self):
        result = build_solution_design({"in_scope": []}, EMPTY_METADATA)
        dm = result["data_model"]
        assert any("Account" in entry for entry in dm)
        assert any("Contact" in entry for entry in dm)

    def test_in_scope_items_appear_in_data_model(self):
        items = ["Create Lead record", "Convert Lead to Opportunity"]
        result = build_solution_design({"in_scope": items}, EMPTY_METADATA)
        dm = result["data_model"]
        assert any("Create Lead record" in entry or "Convert Lead" in entry for entry in dm), (
            f"Expected in-scope item text in data_model. Got: {dm}"
        )


# ---------------------------------------------------------------------------
# Mixed in_scope (multiple component types)
# ---------------------------------------------------------------------------

class TestMixedInScope:
    def test_mixed_scope_populates_all_three_categories(self):
        in_scope = [
            "Create Lead intake form",          # → LWC
            "Convert Lead to Opportunity",       # → Apex
            "Send notification to manager",      # → Flow
        ]
        result = build_solution_design({"in_scope": in_scope}, EMPTY_METADATA)
        arch = result["architecture"]
        assert len(arch["lwc"]) >= 1
        assert len(arch["apex"]) >= 1
        assert len(arch["flows"]) >= 1

    def test_component_names_derived_from_scope_not_generic(self):
        in_scope = ["Create Lead intake form", "Convert Lead to Opportunity"]
        result = build_solution_design({"in_scope": in_scope}, EMPTY_METADATA)
        arch = result["architecture"]
        all_names = arch["lwc"] + arch["apex"] + arch["flows"]
        # At least one name should reference "Lead"
        assert any("Lead" in name for name in all_names), (
            f"No 'Lead'-derived name found in {all_names}"
        )
