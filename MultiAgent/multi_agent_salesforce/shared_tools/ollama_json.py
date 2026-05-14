from __future__ import annotations

import json
import re
from typing import Any

from shared_tools.llm_settings import MODEL_NAME, MODEL_TEMPERATURE, MODEL_TOP_P

try:
    import ollama
except Exception:  # pragma: no cover - dependency may be unavailable in tests
    ollama = None


def _extract_json_candidate(text: str) -> str:
    """Robustly extract a JSON candidate from text, handling common LLM formatting issues."""
    stripped = text.strip()
    
    # 1. Look for JSON code fences first
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", stripped, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced.group(1)

    # 2. Look for the outermost braces
    brace_match = re.search(r"(\{.*\})", stripped, flags=re.DOTALL)
    if brace_match:
        candidate = brace_match.group(1)
        # Basic cleanup: remove common LLM "junk" after the closing brace
        last_brace = candidate.rfind('}')
        if last_brace != -1:
            candidate = candidate[:last_brace + 1]
        return candidate

    return stripped


def generate_json_with_fallback(
    *,
    system_prompt: str,
    user_prompt: str,
    fallback_payload: dict[str, Any],
) -> dict[str, Any]:
    if ollama is None:
        return {
            "ok": False,
            "payload": fallback_payload,
            "error": "ollama package not installed",
            "raw": "",
        }

    instruction = (
        "Return only valid JSON object. Do not include markdown, explanations, or code fences."
    )
    try:
        response = ollama.chat(
            model=MODEL_NAME,
            options={"temperature": MODEL_TEMPERATURE, "top_p": MODEL_TOP_P},
            messages=[
                {"role": "system", "content": f"{system_prompt}\n\n{instruction}"},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw_text = response.get("message", {}).get("content", "").strip()
        candidate = _extract_json_candidate(raw_text)
        parsed = json.loads(candidate)
        if not isinstance(parsed, dict):
            raise ValueError("Model output JSON is not an object.")
        return {"ok": True, "payload": parsed, "error": None, "raw": raw_text}
    except Exception as exc:
        return {
            "ok": False,
            "payload": fallback_payload,
            "error": str(exc),
            "raw": "",
        }
