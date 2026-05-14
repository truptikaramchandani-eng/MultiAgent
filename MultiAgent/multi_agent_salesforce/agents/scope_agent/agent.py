from __future__ import annotations

from .formatter import format_output
from .prompt import SYSTEM_PROMPT
from .tool_impl import derive_scope
from shared_tools.llm_client import generate_json_with_fallback


class ScopeUnderstandingAgent:
    name = "scope_agent"

    def run(self, requirement_output: dict) -> dict:
        fallback = derive_scope(requirement_output)
        response = generate_json_with_fallback(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=(
                "Based on the requirement analysis JSON below, return ONLY a JSON object with "
                "exactly five keys: in_scope, out_of_scope, assumptions, dependencies, data_model.\n\n"
                "Each in_scope entry must be a full descriptive sentence (not just a label) "
                "explaining what Salesforce capability will be built or configured.\n\n"
                "The data_model list must contain one entry per key Salesforce object in this format:\n"
                "  'ObjectAPIName (standard|custom): purpose -- Key fields: field1 (Type), field2 (Type)'\n\n"
                f"Requirement analysis:\n{requirement_output}"
            ),
            fallback_payload=fallback,
        )
        try:
            return format_output(response["payload"])
        except Exception:
            return format_output(fallback)
