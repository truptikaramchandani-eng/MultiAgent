TOOL_DEFINITIONS = [
    {
        "name": "build_solution_design",
        "description": "Generate metadata-aware architecture recommendations.",
        "input_schema": {
            "type": "object",
            "properties": {
                "scope_output": {
                    "type": "object",
                    "description": "The scoping analysis output produced by the scope agent, containing categorised in-scope and out-of-scope items, assumptions, and dependencies.",
                    "properties": {
                        "in_scope": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of features, processes, or capabilities that are included in the project scope.",
                        },
                        "out_of_scope": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of features, processes, or capabilities explicitly excluded from the project scope.",
                        },
                        "assumptions": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of assumptions made during scope analysis (e.g. platform availability, user roles present).",
                        },
                        "dependencies": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of external systems, services, or conditions that the solution depends on.",
                        },
                    },
                },
                "metadata": {
                    "type": "object",
                    "description": "Salesforce org metadata relevant to the solution, describing the objects and relationships available in the target environment.",
                    "properties": {
                        "objects": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of Salesforce object API names present in the org (e.g. 'Lead', 'Opportunity', 'Account').",
                        },
                        "relationships": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of relationship descriptions between Salesforce objects (e.g. 'Opportunity belongs to Account').",
                        },
                    },
                },
            },
            "required": ["scope_output", "metadata"],
        },
    }
]
