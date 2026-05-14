from __future__ import annotations

from pydantic import BaseModel, Field


class RequirementAnalysisOutput(BaseModel):
    business_requirements: list[str] = Field(default_factory=list)
    functional_requirements: list[str] = Field(default_factory=list)
    users: list[str] = Field(default_factory=list)
    entities: list[str] = Field(default_factory=list)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)


def validate_requirement_output(payload: dict) -> RequirementAnalysisOutput:
    return RequirementAnalysisOutput.model_validate(payload)
