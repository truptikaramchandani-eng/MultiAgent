from __future__ import annotations

from .formatter import format_output
from .prompt import SYSTEM_PROMPT
from .tool_impl import classify_requirement_technology, extract_requirement_sections
from shared_tools.llm_client import generate_json_with_fallback


class RequirementAnalysisAgent:
    name = "requirement_agent"

    def run(self, requirement_text: str) -> dict:
        technology = classify_requirement_technology(requirement_text)
        if technology == "non_salesforce":
            return {
                "warning": (
                    "Non-Salesforce requirement detected. "
                    "Requirement analysis supports Salesforce requirements only."
                )
            }

        fallback = extract_requirement_sections(requirement_text)
        response = generate_json_with_fallback(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=(
                "Analyze the requirement and return JSON with keys: "
                "business_requirements, functional_requirements, users, entities, inputs, outputs.\n\n"
                f"Requirement text:\n{requirement_text}"
            ),
            fallback_payload=fallback,
        )
        try:
            return format_output(response["payload"])
        except Exception:
            return format_output(fallback)
