import httpx
from .config import setting

async def complete(system, user, max_tokens=1800):
    base = setting("LLM_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
    key = setting("LLM_API_KEY", "ollama")
    model = setting("LLM_MODEL", "qwen2.5:7b")
    payload = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0.2, "max_tokens": max_tokens}
    async with httpx.AsyncClient(timeout=150) as c:
        r = await c.post(base + "/chat/completions", headers={"Authorization": f"Bearer {key}"}, json=payload)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
