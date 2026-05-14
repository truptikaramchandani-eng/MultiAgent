from __future__ import annotations

from agents.requirement_agent.agent import RequirementAnalysisAgent
from core.pipeline import MultiAgentPipeline
from shared_tools.metadata_helper import compact_metadata_for_llm
from shared_tools.salesforce_tool import MOCK_METADATA


def test_pipeline_runs_in_required_sequence() -> None:
    pipeline = MultiAgentPipeline(sf_mode="mock")
    result = pipeline.run(
        username="demo@example.com",
        password="password",
        security_token="token",
        raw_text=(
            "Business objective is to improve lead conversion. "
            "System should allow sales user to upload intake notes and view output dashboard."
        ),
    )

    assert "requirement_analysis" in result
    assert "scope_understanding" in result
    assert "solution_design" in result


def test_output_shapes_match_required_json_contracts() -> None:
    pipeline = MultiAgentPipeline(sf_mode="mock")
    result = pipeline.run(
        username="demo@example.com",
        password="password",
        security_token="token",
        raw_text="Users must create and update account records and display output reports.",
    )

    req = result["requirement_analysis"]
    assert set(req.keys()) == {
        "business_requirements",
        "functional_requirements",
        "users",
        "entities",
        "inputs",
        "outputs",
    }

    scope = result["scope_understanding"]
    assert set(scope.keys()) == {"in_scope", "out_of_scope", "assumptions", "dependencies"}

    solution = result["solution_design"]
    assert set(solution.keys()) == {"architecture", "data_model", "integrations"}
    assert set(solution["architecture"].keys()) == {"lwc", "apex", "flows"}


def test_solution_design_uses_metadata() -> None:
    pipeline = MultiAgentPipeline(sf_mode="mock")
    result = pipeline.run(
        username="demo@example.com",
        password="password",
        security_token="token",
        raw_text="System should allow users to create opportunities.",
    )

    data_model = result["solution_design"]["data_model"]
    assert any("Account" in entry for entry in data_model)
    assert any("Opportunity" in entry or "Lead" in entry for entry in data_model)


def test_compact_metadata_limits_payload() -> None:
    compact = compact_metadata_for_llm(MOCK_METADATA, max_objects=3, max_fields=2)
    assert len(compact["objects"]) <= 3
    for obj in compact["objects"]:
        assert len(compact["fields"][obj]) <= 2
    assert len(compact["relationships"]) <= 12


def test_requirement_agent_falls_back_on_invalid_model_json(monkeypatch) -> None:
    def invalid_response(**kwargs):
        return {
            "ok": True,
            "payload": {"wrong": "shape"},
            "error": None,
            "raw": "not valid schema",
        }

    monkeypatch.setattr("agents.requirement_agent.agent.generate_json_with_fallback", invalid_response)

    output = RequirementAnalysisAgent().run("System should allow users to create accounts.")
    assert set(output.keys()) == {
        "business_requirements",
        "functional_requirements",
        "users",
        "entities",
        "inputs",
        "outputs",
    }


def test_requirement_agent_returns_warning_for_non_salesforce(monkeypatch) -> None:
    def fail_if_called(**kwargs):
        raise AssertionError("LLM call should be skipped for non-Salesforce requirements")

    monkeypatch.setattr("agents.requirement_agent.agent.generate_json_with_fallback", fail_if_called)

    output = RequirementAnalysisAgent().run("Please implement this in SAP with Fiori screens.")
    assert set(output.keys()) == {"warning"}
    assert "Non-Salesforce requirement detected" in output["warning"]


def test_requirement_agent_defaults_unspecified_to_salesforce(monkeypatch) -> None:
    def deterministic_response(**kwargs):
        return {
            "ok": True,
            "payload": {
                "business_requirements": ["Improve conversion"],
                "functional_requirements": ["System should allow record creation"],
                "users": ["Sales user"],
                "entities": ["Account"],
                "inputs": ["Form data"],
                "outputs": ["Dashboard"],
            },
            "error": None,
            "raw": "",
        }

    monkeypatch.setattr("agents.requirement_agent.agent.generate_json_with_fallback", deterministic_response)

    output = RequirementAnalysisAgent().run("Users should be able to create records quickly.")
    assert set(output.keys()) == {
        "business_requirements",
        "functional_requirements",
        "users",
        "entities",
        "inputs",
        "outputs",
    }
