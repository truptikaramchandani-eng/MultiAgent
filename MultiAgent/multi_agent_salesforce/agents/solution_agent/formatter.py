from __future__ import annotations

from .schema import validate_solution_output


def format_output(payload: dict) -> dict:
    validated = validate_solution_output(payload)
    return validated.model_dump()
