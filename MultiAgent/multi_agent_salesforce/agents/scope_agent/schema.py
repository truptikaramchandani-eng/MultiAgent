from __future__ import annotations

from pydantic import BaseModel, Field


class ScopeUnderstandingOutput(BaseModel):
    in_scope: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    data_model: list[str] = Field(default_factory=list)


def validate_scope_output(payload: dict) -> ScopeUnderstandingOutput:
    return ScopeUnderstandingOutput.model_validate(payload)
