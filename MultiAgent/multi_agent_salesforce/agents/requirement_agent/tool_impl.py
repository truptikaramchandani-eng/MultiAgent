from __future__ import annotations

import re

# Explicit technology terms used to decide boundary behavior.
_SALESFORCE_TECH_TERMS: tuple[str, ...] = (
    "salesforce",
    "sf",
    "sales cloud",
    "service cloud",
    "experience cloud",
    "marketing cloud",
    "commerce cloud",
    "force.com",
    "apex",
    "lwc",
    "lightning",
    "visualforce",
    "flows",
)

_NON_SALESFORCE_TECH_TERMS: tuple[str, ...] = (
    "sap",
    "servicenow",
    "dynamics 365",
    "dynamics",
    "oracle",
    "workday",
    "hubspot",
    "zoho",
    "netsuite",
)

# Extended keyword sets used for both initial matching and enrichment scoring
_SECTION_KEYWORDS: dict[str, list[str]] = {
    "business_requirements": [
        "goal", "objective", "business", "need", "purpose", "strategy",
        "value", "benefit", "outcome", "vision", "mission", "priority",
        "requirement", "enable", "improve", "increase", "reduce",
    ],
    "functional_requirements": [
        "must", "should", "system", "allow", "create", "update", "delete",
        "manage", "process", "handle", "support", "provide", "implement",
        "feature", "function", "capability", "ability", "perform", "execute",
        "track", "monitor", "validate", "ensure", "platform",
    ],
    "users": [
        "user", "agent", "manager", "admin", "customer", "rep", "sales",
        "staff", "team", "role", "person", "people", "stakeholder",
        "operator", "analyst", "executive", "owner",
    ],
    "entities": [
        "account", "contact", "opportunity", "case", "lead", "record",
        "object", "field", "data", "model", "entity", "table", "schema",
        "pipeline", "stage", "status", "type",
    ],
    "inputs": [
        "input", "enter", "upload", "paste", "submit", "provide", "supply",
        "fill", "form", "field", "capture", "collect", "receive", "import",
    ],
    "outputs": [
        "output", "display", "report", "dashboard", "show", "view", "export",
        "generate", "produce", "render", "present", "visualise", "visualize",
        "result", "summary", "notification", "alert",
    ],
}

_ACTION_VERBS: tuple[str, ...] = (
    "create", "update", "delete", "convert", "assign", "route", "approve",
    "notify", "display", "show", "generate", "calculate", "validate",
    "process", "track", "manage", "upload", "import", "export", "sync",
)

_ENTITY_HINTS: tuple[str, ...] = (
    "account", "contact", "opportunity", "case", "lead", "record",
    "quote", "order", "task", "event",
)


def _split_sentences(text: str) -> list[str]:
    sentences = re.split(r"[.\n]+", text)
    return [s.strip(" -\t") for s in sentences if s.strip()]


def _score_sentence(sentence: str, keywords: list[str]) -> int:
    """Return the number of keywords found in the sentence (case-insensitive)."""
    lower = sentence.lower()
    return sum(1 for k in keywords if k in lower)


def _summarize_functional_sentence(sentence: str) -> str:
    """Compress broad functional text into an action-oriented requirement phrase."""
    cleaned = re.sub(r"\s+", " ", sentence).strip()
    lower = cleaned.lower()

    # Pattern: "allow/enable ... to <verb phrase>"
    allow_enable_pattern = (
        r"(?:allow|enable)\s+(?:[a-z0-9]+\s+){0,6}?to\s+"
        r"([a-z]+(?:\s+[a-z0-9]+){0,6})"
    )
    match = re.search(allow_enable_pattern, lower)
    if match:
        candidate = match.group(1).strip()
    else:
        # Pattern: direct action phrase beginning with an action verb
        action_pattern = r"\b(" + "|".join(_ACTION_VERBS) + r")(?:\s+[a-z0-9]+){0,6}"
        direct = re.search(action_pattern, lower)
        candidate = direct.group(0).strip() if direct else cleaned

    # Trim filler terms to keep phrases specific and compact.
    filler = {
        "users", "user", "system", "platform", "the", "a", "an", "to",
        "and", "or", "with", "for", "by", "of", "that", "this",
    }
    tokens = [t for t in re.findall(r"[a-z0-9]+", candidate) if t not in filler]

    # Keep up to 5 tokens after the action to avoid vague or overly long items.
    if tokens:
        action = tokens[0]
        remainder = tokens[1:6]
        phrase = " ".join([action] + remainder).strip()
    else:
        phrase = cleaned

    # Ensure at least one entity hint is included where possible.
    if not any(entity in phrase for entity in _ENTITY_HINTS):
        for entity in _ENTITY_HINTS:
            if entity in lower:
                phrase = f"{phrase} {entity}".strip()
                if entity != "record":
                    phrase = f"{phrase} record"
                break

    return phrase[:1].upper() + phrase[1:] if phrase else cleaned


def classify_requirement_technology(text: str) -> str:
    """Classify requirement technology as salesforce/non_salesforce/unspecified."""
    lower = text.lower()
    has_salesforce_terms = any(term in lower for term in _SALESFORCE_TECH_TERMS)
    has_non_salesforce_terms = any(term in lower for term in _NON_SALESFORCE_TECH_TERMS)

    if has_salesforce_terms:
        return "salesforce"
    if has_non_salesforce_terms:
        return "non_salesforce"
    return "unspecified"


def _enrich_empty_sections(
    sections: dict[str, list[str]],
    lines: list[str],
) -> None:
    """Populate empty sections using heuristic keyword scoring.

    For each empty section, find the sentence with the highest keyword score
    for that section and add it.  If no sentence scores above zero, fall back
    to the first sentence that is not already assigned to another section.
    Modifies *sections* in-place.
    """
    # Collect sentences already assigned to at least one section
    assigned: set[str] = {s for bucket in sections.values() for s in bucket}

    for section_name, bucket in sections.items():
        if bucket:
            continue  # already populated — skip

        keywords = _SECTION_KEYWORDS.get(section_name, [])

        # Score every sentence against this section's keyword set
        best_sentence: str | None = None
        best_score = 0
        for sentence in lines:
            score = _score_sentence(sentence, keywords)
            if score > best_score:
                best_score = score
                best_sentence = sentence

        if best_sentence is not None and best_score > 0:
            bucket.append(best_sentence)
        else:
            # No keyword match — fall back to the first unassigned sentence
            for sentence in lines:
                if sentence not in assigned:
                    bucket.append(sentence)
                    assigned.add(sentence)
                    break
            else:
                # All sentences are already assigned; reuse the first one
                if lines:
                    bucket.append(lines[0])


def extract_requirement_sections(text: str) -> dict:
    lines = _split_sentences(text)

    business = [l for l in lines if any(k in l.lower() for k in ["goal", "objective", "business", "need"])]
    functional = [
        _summarize_functional_sentence(l)
        for l in lines
        if any(k in l.lower() for k in ["must", "should", "system", "allow", "create", "update"])
    ]
    users = [l for l in lines if any(k in l.lower() for k in ["user", "agent", "manager", "admin", "customer"])]
    entities = [l for l in lines if any(k in l.lower() for k in ["account", "contact", "opportunity", "case", "lead", "record"])]
    inputs = [l for l in lines if any(k in l.lower() for k in ["input", "enter", "upload", "paste"])]
    outputs = [l for l in lines if any(k in l.lower() for k in ["output", "display", "report", "dashboard"])]

    if not functional:
        functional = lines[:5]

    sections = {
        "business_requirements": list(dict.fromkeys(business)),
        "functional_requirements": list(dict.fromkeys(functional)),
        "users": list(dict.fromkeys(users)),
        "entities": list(dict.fromkeys(entities)),
        "inputs": list(dict.fromkeys(inputs)),
        "outputs": list(dict.fromkeys(outputs)),
    }

    # Enrichment fallback: if any section is still empty and the input is
    # non-trivial (more than one sentence), distribute sentences using
    # heuristic scoring so no section is left empty.
    has_empty = any(not v for v in sections.values())
    if has_empty and len(lines) > 1:
        _enrich_empty_sections(sections, lines)

    return sections
