from __future__ import annotations

from .schema import validate_scope_output


def format_output(payload: dict) -> dict:
    validated = validate_scope_output(payload)
    return validated.model_dump()
