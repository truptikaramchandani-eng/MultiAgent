from __future__ import annotations

from agents.requirement_agent.agent import RequirementAnalysisAgent
from agents.scope_agent.agent import ScopeUnderstandingAgent
from agents.solution_agent.agent import SolutionDesignAgent


def build_agent_registry() -> dict:
    return {
        "requirement": RequirementAnalysisAgent(),
        "scope": ScopeUnderstandingAgent(),
        "solution": SolutionDesignAgent(),
    }
