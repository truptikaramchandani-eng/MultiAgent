from __future__ import annotations

import re


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_pascal_case(text: str) -> str:
    """Convert a phrase to PascalCase by capitalising each word token."""
    words = re.findall(r"[A-Za-z]+", text)
    return "".join(w.capitalize() for w in words)


def _extract_key_phrase(item: str) -> str:
    """Return the most meaningful noun/verb phrase from a scope item.

    Strategy: strip common stop-words and short connectors, keep the first
    2-3 meaningful tokens so the generated name stays readable.
    """
    stop_words = {
        "a", "an", "the", "to", "for", "of", "in", "on", "at", "by",
        "with", "and", "or", "is", "are", "be", "as", "from", "into",
        "that", "this", "it", "its", "via", "per",
    }
    tokens = re.findall(r"[A-Za-z]+", item)
    meaningful = [t for t in tokens if t.lower() not in stop_words]
    # Keep up to 3 tokens to avoid overly long names
    return " ".join(meaningful[:3]) if meaningful else item


def _classify_item(item: str) -> str:
    """Return 'lwc', 'apex', or 'flow' based on keyword heuristics."""
    lower = item.lower()

    # Apex: server-side logic keywords (checked before flow to avoid overlap
    # on "convert" which maps to Apex)
    apex_keywords = {
        "process", "calculate", "validate", "service", "logic",
        "trigger", "bulk", "callout", "convert",
    }
    # "send"/"notify"/"email" → Apex when combined with complex indicators
    apex_complex_keywords = {"send", "notify", "email"}

    # LWC: UI / interaction keywords
    lwc_keywords = {
        "create", "form", "intake", "input", "ui", "console",
        "display", "view", "dashboard", "show",
    }

    # Flow: declarative automation keywords
    flow_keywords = {
        "notify", "alert", "email", "approval", "automate",
        "update", "assign", "route",
    }

    # Check Apex first (higher specificity for "convert", "process", etc.)
    if any(kw in lower for kw in apex_keywords):
        return "apex"

    # "send"/"notify"/"email" → Apex if "complex" indicators present, else Flow
    if any(kw in lower for kw in apex_complex_keywords):
        complex_indicators = {"complex", "batch", "bulk", "callout", "api", "integration"}
        if any(ci in lower for ci in complex_indicators):
            return "apex"
        return "flow"

    # LWC
    if any(kw in lower for kw in lwc_keywords):
        return "lwc"

    # Flow
    if any(kw in lower for kw in flow_keywords):
        return "flow"

    # Default: LWC (custom UI is the most common catch-all)
    return "lwc"


def _make_component_name(item: str, component_type: str) -> str:
    """Derive a PascalCase component name from a scope item and its type."""
    phrase = _extract_key_phrase(item)
    base = _to_pascal_case(phrase)

    suffix_map = {
        "lwc": _lwc_suffix(item),
        "apex": _apex_suffix(item),
        "flow": "Flow",
    }
    suffix = suffix_map.get(component_type, "")
    # Avoid doubling the suffix if the base already ends with it
    if base.endswith(suffix):
        return base
    return base + suffix


def _make_component_entry(item: str, component_type: str) -> str:
    """Return a detailed string: '<ComponentName>: <description>'."""
    name = _make_component_name(item, component_type)
    lower = item.lower()

    if component_type == "lwc":
        if any(kw in lower for kw in ("display", "view", "dashboard", "show")):
            detail = (
                f"Lightning Web Component that renders a real-time dashboard for '{item}'. "
                "Fetches data via an Apex controller using @wire, supports column sorting and "
                "filtering, and is embedded on the relevant record page layout."
            )
        elif "convert" in lower:
            detail = (
                f"Lightning Web Component console for '{item}'. "
                "Presents a guided multi-step wizard that collects conversion details, "
                "calls an Apex service for the conversion transaction, and displays the "
                "resulting record link on success."
            )
        else:
            detail = (
                f"Lightning Web Component form for '{item}'. "
                "Provides client-side field validation, conditional field visibility, "
                "and submits the record via an Apex controller. Deployed as a Quick Action "
                "or embedded on the relevant object's record page."
            )

    elif component_type == "apex":
        if "trigger" in lower:
            detail = (
                f"Apex Trigger on the relevant object for '{item}'. "
                "Delegates all logic to a handler class following the one-trigger-per-object "
                "pattern. Handles before/after insert and update events."
            )
        elif any(kw in lower for kw in ("convert",)):
            detail = (
                f"Apex Service class for '{item}'. "
                "Encapsulates the conversion DML operations in a single transaction with "
                "savepoint/rollback support. Exposes an @AuraEnabled method consumed by the "
                "companion LWC component."
            )
        elif any(kw in lower for kw in ("validate", "calculate")):
            detail = (
                f"Apex Service class for '{item}'. "
                "Implements business rule validation and/or calculation logic that cannot be "
                "expressed declaratively. Called from a trigger handler or an @AuraEnabled "
                "controller method."
            )
        else:
            detail = (
                f"Apex Service class for '{item}'. "
                "Handles server-side processing, DML operations, and any external callouts "
                "required. Exposes @AuraEnabled methods for LWC consumption and is covered "
                "by unit tests using @isTest mocks."
            )

    else:  # flow
        if any(kw in lower for kw in ("notify", "alert", "email")):
            detail = (
                f"Record-Triggered Flow for '{item}'. "
                "Fires after a record save when the trigger condition is met. Sends an "
                "email alert or in-app notification to the relevant user(s) using a "
                "standard Email Alert action. No Apex required."
            )
        elif any(kw in lower for kw in ("approval",)):
            detail = (
                f"Approval Process Flow for '{item}'. "
                "Implements a multi-step approval using Salesforce Approval Processes or "
                "a Flow Approval element. Routes to the correct approver based on record "
                "criteria and sends automated notifications at each step."
            )
        elif any(kw in lower for kw in ("assign", "route")):
            detail = (
                f"Record-Triggered Flow for '{item}'. "
                "Evaluates assignment rules on record creation or update and sets the "
                "OwnerId or queue membership accordingly. Runs after save to avoid "
                "recursive trigger issues."
            )
        else:
            detail = (
                f"Automated Flow for '{item}'. "
                "Implements declarative automation triggered by a record change or schedule. "
                "Updates related records, sends notifications, or invokes sub-flows as needed. "
                "Preferred over Apex for maintainability."
            )

    return f"{name}: {detail}"


def _lwc_suffix(item: str) -> str:
    lower = item.lower()
    if any(kw in lower for kw in ("display", "view", "dashboard", "show")):
        return "Dashboard"
    if any(kw in lower for kw in ("convert",)):
        return "Console"
    return "Form"


def _apex_suffix(item: str) -> str:
    lower = item.lower()
    if "trigger" in lower:
        return "Trigger"
    if any(kw in lower for kw in ("handler", "handle")):
        return "Handler"
    return "Service"


def _derive_subject_from_context(in_scope: list[str], objects: list[str]) -> str:
    """Return a best-effort subject phrase from in-scope items or metadata."""
    if in_scope:
        phrase = _extract_key_phrase(in_scope[0])
        if phrase:
            return phrase
    if objects:
        return objects[0]
    return "Record Management"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_solution_design(scope_output: dict, metadata: dict) -> dict:
    objects = metadata.get("objects", [])
    relationships = metadata.get("relationships", [])
    in_scope = scope_output.get("in_scope", [])

    lwc_components: list[str] = []
    apex_components: list[str] = []
    flow_components: list[str] = []

    for item in in_scope:
        component_type = _classify_item(item)
        entry = _make_component_entry(item, component_type)
        if component_type == "lwc":
            lwc_components.append(entry)
        elif component_type == "apex":
            apex_components.append(entry)
        else:
            flow_components.append(entry)

    # Create dynamic fallbacks for missing categories using in-scope text and
    # metadata-derived objects so architecture stays contextual.
    subject = _derive_subject_from_context(in_scope, objects)
    subject_pascal = _to_pascal_case(subject) or "RecordManagement"
    subject_lower = subject.lower()

    if not lwc_components:
        lwc_name = f"{subject_pascal}Workspace"
        lwc_components = [
            f"{lwc_name}: Lightning Web Component workspace for '{subject}'. "
            "Provides create/edit/view interactions with client-side validation and "
            "server calls through an Apex controller."
        ]
    if not apex_components:
        apex_name = f"{subject_pascal}Service"
        apex_components = [
            f"{apex_name}: Apex service layer for '{subject}'. "
            "Implements server-side business logic, validation, and DML orchestration. "
            "Exposes @AuraEnabled methods for UI consumption and supports bulk-safe execution."
        ]
    if not flow_components:
        flow_name = f"{subject_pascal}AutomationFlow"
        flow_components = [
            f"{flow_name}: Declarative Flow for '{subject}'. "
            "Automates post-save actions such as field updates, routing, and notifications "
            "using record-triggered logic where appropriate."
        ]

    architecture = {
        "lwc": lwc_components,
        "apex": apex_components,
        "flows": flow_components,
    }

    # Detailed data model recommendations
    data_model: list[str] = []
    for obj in objects:
        data_model.append(
            f"{obj} (standard object): reuse as-is; add custom fields only where "
            "standard fields do not cover the requirement."
        )
    if not data_model:
        data_model = [
            f"{subject_pascal} (candidate primary object): confirm whether an existing standard "
            "object can represent this domain before introducing a custom object.",
            "Account (standard object): use for customer/account-level context and extend with "
            "custom fields only when required.",
            "Contact (standard object): use for person-level data and relate to Account through "
            "the standard relationship.",
        ]
    for rel in relationships:
        data_model.append(
            f"Relationship — {rel}: leverage the existing relationship; avoid creating "
            "a redundant junction object unless many-to-many cardinality is required."
        )
    for item in in_scope[:5]:
        data_model.append(
            f"Data requirement for '{item}': identify the primary object(s) involved, "
            "add custom fields if needed, and ensure field-level security is configured "
            "for all relevant profiles."
        )

    # Integrations
    integrations = [
        "Salesforce Metadata API: used at design time to introspect available objects, "
        "fields, and relationships in the target org. No runtime dependency.",
    ]
    if any(kw in subject_lower for kw in ("email", "notify", "alert")):
        integrations.append(
            "Salesforce Email Services / Notification actions: used for outbound notification "
            "delivery configured through Flow or Apex depending on complexity."
        )
    # Add integration entries for any in-scope items that imply external connectivity
    for item in in_scope:
        lower = item.lower()
        if any(kw in lower for kw in ("integrat", "api", "callout", "external", "sync", "import", "export")):
            integrations.append(
                f"External integration for '{item}': implement via an Apex HttpCallout class "
                "with a Named Credential for endpoint and auth management. Use a Custom Metadata "
                "Type for environment-specific configuration (sandbox vs production URLs)."
            )
            break  # one generic integration entry is enough if multiple items match

    return {
        "architecture": architecture,
        "data_model": data_model,
        "integrations": integrations,
    }
