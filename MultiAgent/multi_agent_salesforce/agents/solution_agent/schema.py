from __future__ import annotations

from pydantic import BaseModel, Field


class ArchitectureOutput(BaseModel):
    lwc: list[str] = Field(default_factory=list)
    apex: list[str] = Field(default_factory=list)
    flows: list[str] = Field(default_factory=list)


class SolutionDesignOutput(BaseModel):
    architecture: ArchitectureOutput = Field(default_factory=ArchitectureOutput)
    data_model: list[str] = Field(default_factory=list)
    mermaid_er: str = Field(default="", description="Mermaid ER diagram code representing the data model")
    integrations: list[str] = Field(default_factory=list)


def validate_solution_output(payload: dict) -> SolutionDesignOutput:
    return SolutionDesignOutput.model_validate(payload)
