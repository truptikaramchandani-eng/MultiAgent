from __future__ import annotations

from .formatter import format_output
from .prompt import SYSTEM_PROMPT
from .tool_impl import build_solution_design
from shared_tools.llm_client import generate_json_with_fallback


class SolutionDesignAgent:
    name = "solution_agent"

    def run(self, scope_output: dict, metadata: dict) -> dict:
        fallback = build_solution_design(scope_output, metadata)
        response = generate_json_with_fallback(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=(
                "Design a detailed Salesforce solution architecture as JSON.\n\n"
                "For EACH in-scope item, produce a component entry in the format:\n"
                "  '<ComponentName>: <detailed description explaining purpose, trigger, "
                "key logic, deployment location, and any dependencies>'\n\n"
                "For data_model, describe each object with field-level recommendations, "
                "custom field suggestions, and security considerations.\n\n"
                "For integrations, describe the integration pattern, authentication method, "
                "error handling approach, and any middleware or Named Credentials required.\n\n"
                "Prefer standard objects, avoid overengineering, and prefer Flow over Apex "
                "for declarative automation.\n\n"
                f"In-scope items:\n{scope_output.get('in_scope', [])}\n\n"
                f"Assumptions:\n{scope_output.get('assumptions', [])}\n\n"
                f"Dependencies:\n{scope_output.get('dependencies', [])}\n\n"
                f"Available Salesforce metadata:\n{metadata}"
            ),
            fallback_payload=fallback,
        )
        try:
            return format_output(response["payload"])
        except Exception:
            return format_output(fallback)
