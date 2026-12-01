"""Practical starter modules for SUPER AI CHIP 0. Hardware/OS actions are opt-in."""
from pathlib import Path
import os, platform, shutil, re, json, time
ROOT = Path(__file__).resolve().parent.parent
MEMORY = ROOT / "data" / "memory.json"
PROJECTS = ROOT / "workspace" / "generated"

def hardware_status():
    info = {"platform": platform.platform(), "python": platform.python_version(), "processor": platform.processor() or "unknown",
            "cpu_count": os.cpu_count(), "ram_gb": None, "gpu": "Not detected by core module",
            "npu": "OS/vendor-specific detection required",
            "tools": {x: shutil.which(x) is not None for x in ["ollama", "yosys", "iverilog", "verilator", "openroad", "klayout", "git", "node", "python"]}}
    try:
        import psutil
        info["ram_gb"] = round(psutil.virtual_memory().total / 1024**3, 2)
        info["ram_available_gb"] = round(psutil.virtual_memory().available / 1024**3, 2)
        info["cpu_percent"] = psutil.cpu_percent(interval=0.15)
    except Exception: pass
    return info

def get_memory():
    if MEMORY.exists():
        try: return json.loads(MEMORY.read_text(encoding="utf-8"))
        except Exception: return []
    return []
def add_memory(note):
    items = get_memory(); items.append({"note": note[:4000], "created_at": time.time()}); items = items[-500:]
    MEMORY.parent.mkdir(parents=True, exist_ok=True); MEMORY.write_text(json.dumps(items, indent=2), encoding="utf-8")
    return {"saved": True, "items": len(items)}
def search_memory(q):
    q = q.lower().strip()
    return [x for x in reversed(get_memory()) if q in x["note"].lower()][:20]
def security_scan(code):
    rules = [("Possible hard-coded credential", r'(?i)(api[_-]?key|password|secret)\s*[:=]\s*["\'][^"\']{8,}'),
             ("Dangerous shell execution", r'(?i)(os\.system\s*\(|shell\s*=\s*True|subprocess\..*shell\s*=\s*True)'),
             ("Dynamic code execution", r'(?i)(eval\s*\(|exec\s*\()'),
             ("Potential SQL string interpolation", r'(?i)(execute\s*\(\s*f["\']|SELECT.+\+\s*\w+)')]
    findings = []
    for label, pat in rules:
        for m in re.finditer(pat, code): findings.append({"severity": "warning", "issue": label, "offset": m.start()})
    return {"findings": findings, "count": len(findings), "note": "Heuristic scan only; not a substitute for SAST, dependency scanning or human review."}
def build_project(name, kind, description):
    safe = re.sub(r'[^A-Za-z0-9_-]', '-', name).strip('-_')[:48] or "starter-project"
    folder = PROJECTS / safe
    if folder.exists(): raise ValueError("Project folder already exists.")
    folder.mkdir(parents=True)
    readme = f"# {safe}\n\nType: {kind}\n\n{description[:3000]}\n\nGenerated starter scaffold. Review and test before production use.\n"
    (folder / "README.md").write_text(readme, encoding="utf-8")
    (folder / ".gitignore").write_text(".env\n.venv/\nnode_modules/\n__pycache__/\n", encoding="utf-8")
    if kind == "python-api":
        (folder / "main.py").write_text('from fastapi import FastAPI\napp=FastAPI(title="' + safe + '")\n@app.get("/health")\ndef health(): return {"status":"ok"}\n', encoding="utf-8")
        (folder / "requirements.txt").write_text("fastapi\nuvicorn[standard]\n", encoding="utf-8")
    elif kind == "web":
        (folder / "index.html").write_text('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + safe + '</title></head><body><h1>' + safe + '</h1><p>Starter web project</p></body></html>\n', encoding="utf-8")
    elif kind == "chip-rtl":
        (folder / "top.v").write_text("module top(input wire clk, input wire rst_n, output reg [7:0] count);\nalways @(posedge clk) if (!rst_n) count <= 0; else count <= count + 1;\nendmodule\n", encoding="utf-8")
    return {"created": True, "path": str(folder.relative_to(ROOT)), "files": [p.name for p in folder.iterdir()]}
