TOOL_DEFINITIONS = [
    {
        "name": "extract_requirement_sections",
        "description": "Extract business and functional requirement structure from text.",
        "input_schema": {
            "type": "object",
            "description": (
                "Schema for extracting structured requirement sections "
                "(business requirements, functional requirements, users, entities, "
                "inputs, and outputs) from a raw requirement text."
            ),
            "properties": {
                "text": {
                    "type": "string",
                    "description": (
                        "The raw requirement text to analyse. Must be a non-empty string "
                        "describing the business or functional need to be implemented in Salesforce."
                    ),
                }
            },
            "required": ["text"],
        },
    }
]
