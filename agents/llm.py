"""Optional OpenAI-compatible LLM adapter. Safe deterministic fallback is used without credentials."""
import os
import httpx


def llm_enabled() -> bool:
    return bool(os.getenv("BIZAGENT_LLM_API_KEY"))


def chat(system_prompt: str, user_prompt: str, timeout: float = 25.0):
    api_key = os.getenv("BIZAGENT_LLM_API_KEY", "").strip()
    if not api_key:
        return None
    base_url = os.getenv("BIZAGENT_LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("BIZAGENT_LLM_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        response = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        return f"LLM provider unavailable ({type(exc).__name__}). Use the deterministic workflow result below."
