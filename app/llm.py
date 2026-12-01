import httpx
from .config import setting

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def _provider_configs():
    """Return configured providers in priority order; auto mode fails over Gemini -> Groq."""
    provider = setting("LLM_PROVIDER", "custom").strip().lower()

    if provider == "auto":
        configs = []
        gemini_key = setting("LLM_API_KEY", "").strip()
        groq_key = setting("GROQ_API_KEY", "").strip()
        if gemini_key:
            configs.append(("Gemini", GEMINI_BASE_URL, gemini_key,
                            setting("GEMINI_MODEL", "gemini-3.6-flash").strip()))
        if groq_key:
            configs.append(("Groq", GROQ_BASE_URL, groq_key,
                            setting("GROQ_MODEL", "openai/gpt-oss-120b").strip()))
        if not configs:
            raise RuntimeError("No LLM API keys configured. Add LLM_API_KEY (Gemini) and/or GROQ_API_KEY (Groq) in Render Environment.")
        return configs

    if provider == "groq":
        base = setting("LLM_BASE_URL", GROQ_BASE_URL).rstrip("/")
        key = setting("GROQ_API_KEY", "").strip()
        model = setting("LLM_MODEL", "openai/gpt-oss-120b").strip()
        name = "Groq"
    else:
        base = setting("LLM_BASE_URL", GEMINI_BASE_URL).rstrip("/")
        key = setting("LLM_API_KEY", "").strip()
        model = setting("LLM_MODEL", "gemini-3.6-flash").strip()
        name = "Gemini"

    if not key:
        key_name = "GROQ_API_KEY" if provider == "groq" else "LLM_API_KEY"
        raise RuntimeError(f"{name} API key is missing. Add {key_name} in Render Environment.")
    return [(name, base, key, model)]


async def _request_provider(client, name, base, key, model, payload):
    response = await client.post(
        base.rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={**payload, "model": model},
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


async def _complete_with_fallback(payload):
    providers = _provider_configs()
    errors = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(24.0, connect=8.0)) as client:
        for index, (name, base, key, model) in enumerate(providers):
            try:
                return await _request_provider(client, name, base, key, model, payload)
            except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError) as exc:
                status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
                # Fail over for quota/rate-limit, temporary server errors, and network timeouts.
                if index + 1 < len(providers) and (status in (429, 500, 502, 503, 504) or status is None):
                    errors.append(f"{name} unavailable ({status or type(exc).__name__}); trying backup")
                    continue
                if isinstance(exc, httpx.HTTPStatusError):
                    detail = exc.response.text[:500]
                    raise RuntimeError(f"{name} API error HTTP {status}: {detail}") from exc
                raise RuntimeError(f"{name} request failed: {type(exc).__name__}") from exc
    raise RuntimeError("All configured AI providers failed: " + "; ".join(errors))


async def complete(system, user, max_tokens=1800):
    payload = {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    return await _complete_with_fallback(payload)


async def complete_messages(system, messages, max_tokens=1800):
    payload = {
        "messages": [{"role": "system", "content": system}] + messages[-16:],
        "temperature": 0.35,
        "max_tokens": max_tokens,
    }
    return await _complete_with_fallback(payload)


async def generate_image(prompt, size="1024x1024"):
    raise RuntimeError("Image generation is a separate API feature; configure it separately. The chat model is unaffected.")
