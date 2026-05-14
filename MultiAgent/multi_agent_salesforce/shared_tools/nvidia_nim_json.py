"""NVIDIA NIM LLM client — uses the OpenAI-compatible NIM endpoint."""
from __future__ import annotations

import json
import re
from typing import Any

_NIM_BASE_URL = "https://integrate.api.nvidia.com/v1"
_NIM_DEFAULT_MODEL = "meta/llama-3.1-70b-instruct"


def _extract_json_candidate(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        return stripped
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", stripped, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced.group(1)
    brace_match = re.search(r"(\{.*\})", stripped, flags=re.DOTALL)
    if brace_match:
        return brace_match.group(1)
    return stripped


def generate_json_with_fallback(
    *,
    system_prompt: str,
    user_prompt: str,
    fallback_payload: dict[str, Any],
    api_key: str,
    model: str = _NIM_DEFAULT_MODEL,
) -> dict[str, Any]:
    """Generate a JSON response using NVIDIA NIM API (OpenAI-compatible)."""
    try:
        from openai import OpenAI

        client = OpenAI(
            base_url=_NIM_BASE_URL,
            api_key=api_key,
        )

        instruction = (
            "Return only a valid JSON object. "
            "Do not include markdown, explanations, or code fences."
        )

        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": f"{system_prompt}\n\n{instruction}"},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            top_p=0.9,
            max_tokens=4096,
        )

        raw_text = completion.choices[0].message.content.strip()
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
