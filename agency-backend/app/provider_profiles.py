"""Safe, non-secret provider configuration inventory for BMO.

The API reports configured provider names and readiness only; never returns keys,
secret values, or full credential-bearing URLs.
"""
import os

PROVIDER_ENVIRONMENTS = {
    "openai": ("BMO_OPENAI_API_KEY", "https://api.openai.com/v1", "OpenAI"),
    "openrouter": ("BMO_OPENROUTER_API_KEY", "https://openrouter.ai/api/v1", "OpenRouter multi-model gateway"),
    "google_gemini_openai_compat": ("BMO_GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai", "Gemini OpenAI-compatible endpoint"),
    "groq": ("BMO_GROQ_API_KEY", "https://api.groq.com/openai/v1", "Groq hosted inference"),
    "together": ("BMO_TOGETHER_API_KEY", "https://api.together.xyz/v1", "Together AI hosted inference"),
    "fireworks": ("BMO_FIREWORKS_API_KEY", "https://api.fireworks.ai/inference/v1", "Fireworks AI hosted inference"),
    "deepseek": ("BMO_DEEPSEEK_API_KEY", "https://api.deepseek.com/v1", "DeepSeek API"),
    "mistral": ("BMO_MISTRAL_API_KEY", "https://api.mistral.ai/v1", "Mistral API"),
    "xai": ("BMO_XAI_API_KEY", "https://api.x.ai/v1", "xAI API"),
    "custom_openai_compatible": ("BMO_CUSTOM_COMPAT_API_KEY", "", "User-selected compatible endpoint"),
}


def provider_status() -> dict:
    """Return key-presence metadata only. Never expose secret values."""
    items = []
    for provider_id, (key_env, default_base, display_name) in PROVIDER_ENVIRONMENTS.items():
        configured = bool(os.getenv(key_env, "").strip())
        base_env = f"BMO_{provider_id.upper()}_API_BASE"
        custom_base = os.getenv(base_env, "").strip()
        items.append({
            "id": provider_id,
            "name": display_name,
            "configured": configured,
            "key_env": key_env,
            "base_url_env": base_env if not default_base else None,
            "base_url": (custom_base or default_base) if configured else None,
            "status": "ready" if configured else "needs_key",
        })
    return {"secrets_exposed": False, "providers": items}
