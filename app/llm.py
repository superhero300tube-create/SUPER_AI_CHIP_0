import asyncio
import random
import httpx
from .config import setting

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

def _config():
    provider = setting("LLM_PROVIDER", "custom").strip().lower()
    default_base = GROQ_BASE_URL if provider == "groq" else GEMINI_BASE_URL
    base = setting("LLM_BASE_URL", default_base).rstrip("/")
    key = setting("GROQ_API_KEY", "").strip() if provider == "groq" else setting("LLM_API_KEY", "").strip()
    default_model = "openai/gpt-oss-120b" if provider == "groq" else "gemini-3.6-flash"
    model = setting("LLM_MODEL", default_model).strip()
    if not key:
        key_name = "GROQ_API_KEY" if provider == "groq" else "LLM_API_KEY"
        raise RuntimeError(f"LLM API key is missing. Add {key_name} in Render Environment.")
    return base, key, model

async def _chat_completion(client, url, key, payload):
    # Retry temporary rate-limit and capacity errors with bounded backoff.
    for attempt in range(4):
        response = await client.post(url, headers={"Authorization": f"Bearer {key}"}, json=payload)
        if response.status_code in (429, 503) and attempt < 3:
            retry_after = response.headers.get("retry-after")
            try:
                delay = min(float(retry_after), 20.0) if retry_after else (2 ** attempt)
            except ValueError:
                delay = 2 ** attempt
            await asyncio.sleep(delay + random.uniform(0.1, 0.8))
            continue
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

async def complete(system, user, max_tokens=1800):
    base, key, model = _config()
    payload = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0.2, "max_tokens": max_tokens}
    async with httpx.AsyncClient(timeout=httpx.Timeout(40.0, connect=10.0)) as client:
        return await _chat_completion(client, base + "/chat/completions", key, payload)

async def complete_messages(system, messages, max_tokens=1800):
    base, key, model = _config()
    payload = {"model": model, "messages": [{"role": "system", "content": system}] + messages[-16:], "temperature": 0.35, "max_tokens": max_tokens}
    async with httpx.AsyncClient(timeout=httpx.Timeout(40.0, connect=10.0)) as client:
        return await _chat_completion(client, base + "/chat/completions", key, payload)

async def generate_image(prompt, size="1024x1024"):
    raise RuntimeError("Image generation is a separate API feature; configure it separately. The chat model is unaffected.")
