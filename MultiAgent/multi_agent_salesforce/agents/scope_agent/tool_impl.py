from __future__ import annotations


def derive_scope(requirement_output: dict) -> dict:
    functional = requirement_output.get("functional_requirements", [])
    business = requirement_output.get("business_requirements", [])
    entities = requirement_output.get("entities", [])

    in_scope = [item for item in functional if item]

    # Derive out_of_scope: collect sentences from business/functional requirements
    # that were NOT included in in_scope.
    in_scope_set = set(in_scope)
    all_requirements = [item for item in (business + functional) if item]
    out_of_scope_candidates = [
        item for item in all_requirements if item not in in_scope_set
    ]

    if out_of_scope_candidates:
        out_of_scope = out_of_scope_candidates
    else:
        # Generate contextually relevant items based on in-scope content
        in_scope_text = " ".join(in_scope).lower()
        out_of_scope = []
        if "lead" in in_scope_text:
            out_of_scope.append("External CRM migration for Lead data")
        if "opportunity" in in_scope_text:
            out_of_scope.append("Third-party opportunity forecasting engine integration")
        if "case" in in_scope_text or "service" in in_scope_text:
            out_of_scope.append("External ticketing system replacement")
        if "account" in in_scope_text or "contact" in in_scope_text:
            out_of_scope.append("Legacy contact database migration")
        if not out_of_scope:
            out_of_scope.append("Custom external system integrations not described in requirements")

    # Derive assumptions using context-aware heuristics
    all_text = " ".join(in_scope + business + functional).lower()
    assumptions = []

    if "lead" in all_text:
        assumptions.append("Sales Cloud is licensed and available")
    if "case" in all_text or "service" in all_text:
        assumptions.append("Service Cloud is licensed and available")
    if "lwc" in all_text or "lightning" in all_text or "ui" in all_text:
        assumptions.append("Lightning Experience is enabled in the org")

    assumptions.append("A Salesforce sandbox environment is available for development and testing")

    # Derive dependencies using context-aware heuristics
    dependencies = []

    if entities:
        dependencies.append("Salesforce org access with metadata visibility")
    elif any(
        kw in all_text
        for kw in ["object", "field", "record", "account", "contact", "lead", "opportunity", "case"]
    ):
        dependencies.append("Salesforce org access with metadata visibility")

    if "integration" in all_text or "api" in all_text:
        dependencies.append("API credentials and endpoint documentation")

    dependencies.append("Stakeholder sign-off on requirement interpretation")

    return {
        "in_scope": in_scope,
        "out_of_scope": out_of_scope,
        "assumptions": assumptions,
        "dependencies": dependencies,
    }
