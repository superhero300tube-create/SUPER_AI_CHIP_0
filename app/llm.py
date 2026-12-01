import asyncio
import random
import httpx
from .config import setting

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"

def _config():
    base = setting("LLM_BASE_URL", GEMINI_BASE_URL).rstrip("/")
    key = setting("LLM_API_KEY", "").strip()
    model = setting("LLM_MODEL", "gemini-3.6-flash").strip()
    if not key:
        raise RuntimeError("Gemini API key is missing. Add LLM_API_KEY in Render Environment.")
    return base, key, model

async def _chat_completion(client, url, key, payload):
    # Retry temporary Gemini capacity errors with exponential backoff and jitter.
    for attempt in range(4):
        response = await client.post(url, headers={"Authorization": f"Bearer {key}"}, json=payload)
        if response.status_code in (429, 503) and attempt < 3:
            # 429 may be a short RPM/TPM burst; retry briefly. Persistent quota
            # exhaustion must be diagnosed in AI Studio rather than retried forever.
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
    raise RuntimeError("Gemini image generation uses a different image API. Configure it separately; chat model is unaffected.")
