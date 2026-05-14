TOOL_DEFINITIONS = [
    {
        "name": "derive_scope",
        "description": "Derive in-scope, out-of-scope, assumptions, dependencies.",
        "input_schema": {
            "type": "object",
            "properties": {
                "requirement_output": {
                    "type": "object",
                    "description": "The structured requirement analysis output produced by the requirement agent, containing categorised lists of requirements, users, and entities.",
                    "properties": {
                        "functional_requirements": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of functional requirements describing specific system behaviours and capabilities that must be implemented.",
                        },
                        "business_requirements": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of business requirements describing high-level goals, objectives, and business rules that the solution must satisfy.",
                        },
                        "users": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of user roles or personas who will interact with the system (e.g. Sales Rep, Manager, Admin).",
                        },
                        "entities": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "List of Salesforce objects or data entities referenced in the requirements (e.g. Lead, Opportunity, Account, Contact).",
                        },
                    },
                }
            },
            "required": ["requirement_output"],
        },
    }
]
