"""Unified LLM client — dispatches to Ollama, MiniMax, or NVIDIA NIM based on provider setting."""
from __future__ import annotations
from typing import Any, Optional
import logging
from contextvars import ContextVar

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Session-safe configuration using ContextVars
# ---------------------------------------------------------------------------

_provider_var: ContextVar[str] = ContextVar("_provider", default="ollama")
_nvidia_api_key_var: ContextVar[str] = ContextVar("_nvidia_api_key", default="")
_nvidia_model_var: ContextVar[str] = ContextVar("_nvidia_model", default="meta/llama-3.1-70b-instruct")
_minimax_api_key_var: ContextVar[str] = ContextVar("_minimax_api_key", default="")

def configure(
    provider: str = "nvidia_nim",
    nvidia_api_key: str = "",
    nvidia_model: str = "minimax/minimax-01",
    minimax_api_key: str = "",
) -> None:
    """Set the active LLM provider and credentials for the current session thread."""
    _provider_var.set(provider.lower().strip())
    _nvidia_api_key_var.set(nvidia_api_key)
    _nvidia_model_var.set(nvidia_model)
    _minimax_api_key_var.set(minimax_api_key)

def get_provider() -> str:
    return _provider_var.get()

def generate_json_with_fallback(
    *,
    system_prompt: str,
    user_prompt: str,
    fallback_payload: dict[str, Any],
    provider_override: Optional[str] = None
) -> dict[str, Any]:
    """Generate a JSON response from the configured LLM provider."""
    provider = provider_override or _provider_var.get()
    logger.info(f"LLM generate call using provider: {provider}")
    
    result = {"ok": False, "payload": fallback_payload, "error": "Unknown provider"}
    
    # Hybrid Routing: Burst to NVIDIA for diagrams, use local Ollama for chat
    if provider == "nvidia_nim":
        from shared_tools.nvidia_nim_json import generate_json_with_fallback as _nvidia_gen
        result = _nvidia_gen(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            fallback_payload=fallback_payload,
            api_key=_nvidia_api_key_var.get(),
            model=_nvidia_model_var.get()
        )
    else:
        from shared_tools.ollama_json import generate_json_with_fallback as _ollama_gen
        result = _ollama_gen(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            fallback_payload=fallback_payload,
        )

    if not result.get("ok"):
        logger.error(f"{provider} error: {result.get('error')}")
    
    return result.get("payload", fallback_payload)
