import httpx
from .config import setting
def _config():
    return setting("LLM_BASE_URL","http://127.0.0.1:11434/v1").rstrip("/"),setting("LLM_API_KEY","ollama"),setting("LLM_MODEL","qwen2.5:7b")
async def complete(system,user,max_tokens=1800):
    base,key,model=_config();payload={"model":model,"messages":[{"role":"system","content":system},{"role":"user","content":user}],"temperature":0.2,"max_tokens":max_tokens}
    async with httpx.AsyncClient(timeout=150) as c:
        r=await c.post(base+"/chat/completions",headers={"Authorization":f"Bearer {key}"},json=payload);r.raise_for_status();return r.json()["choices"][0]["message"]["content"]
async def complete_messages(system,messages,max_tokens=1800):
    base,key,model=_config();payload={"model":model,"messages":[{"role":"system","content":system}]+messages[-16:],"temperature":0.35,"max_tokens":max_tokens}
    async with httpx.AsyncClient(timeout=150) as c:
        r=await c.post(base+"/chat/completions",headers={"Authorization":f"Bearer {key}"},json=payload);r.raise_for_status();return r.json()["choices"][0]["message"]["content"]
async def generate_image(prompt,size="1024x1024"):
    base=setting("IMAGE_BASE_URL",setting("LLM_BASE_URL","https://api.openai.com/v1")).rstrip("/")
    key=setting("IMAGE_API_KEY",setting("LLM_API_KEY",""));model=setting("IMAGE_MODEL","gpt-image-1")
    if not key or key=="ollama":raise RuntimeError("Configure IMAGE_API_KEY and IMAGE_MODEL in Render or local .env.")
    async with httpx.AsyncClient(timeout=180) as c:
        r=await c.post(base+"/images/generations",headers={"Authorization":f"Bearer {key}"},json={"model":model,"prompt":prompt[:4000],"size":size,"n":1})
        r.raise_for_status();return r.json()
