from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
import uuid, datetime
from .agents import AGENTS
from .orchestrator import run_team
from .research import search_arxiv
from .knowledge import ingest_file, search as rag_search
from .eda import status as eda_status, run as eda_run
from .extended import hardware_status, add_memory, search_memory, security_scan, build_project, get_memory

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="SUPER AI CHIP 0 Advanced", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")

class Task(BaseModel):
    goal: str
    mode: str = "discovery"
    use_llm: bool = True
class MemoryNote(BaseModel):
    note: str
class ScanRequest(BaseModel):
    code: str
class ProjectRequest(BaseModel):
    name: str
    kind: str = "python-api"
    description: str = ""
class RTL(BaseModel):
    filename: str = "design.v"
    code: str

@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")
@app.get("/api/health")
def health():
    return {"status": "ok", "edition": "Ultimate Upgrade", "agents": len(AGENTS),
            "modules": ["hardware-monitor", "memory", "security-scan", "project-builder", "voice-ready", "pc-automation-planner", "research", "chip-design", "developer-tools"]}
@app.get("/api/agents")
def agents():
    return [{"id": a.id, "name": a.name, "specialty": a.specialty} for a in AGENTS]
@app.post("/api/tasks")
async def tasks(x: Task):
    if len(x.goal.strip()) < 8: raise HTTPException(400, "Please enter a more detailed engineering goal.")
    result = await run_team(x.goal, x.mode, x.use_llm)
    result["task_id"] = str(uuid.uuid4())
    result["created_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return result
@app.get("/api/research")
async def research(q: str, limit: int = 8):
    if len(q.strip()) < 3: raise HTTPException(400, "Search query too short.")
    try: return {"query": q, "results": await search_arxiv(q, limit)}
    except Exception as e: raise HTTPException(502, f"Research source unavailable: {type(e).__name__}")
@app.post("/api/knowledge/upload")
async def upload(file: UploadFile = File(...)):
    name = Path(file.filename or "upload.txt").name
    if Path(name).suffix.lower() not in [".pdf", ".txt", ".md"]: raise HTTPException(400, "Only PDF, TXT, MD accepted.")
    dest = ROOT / "data" / "knowledge" / name
    data = await file.read()
    if len(data) > 25 * 1024 * 1024: raise HTTPException(413, "Maximum upload is 25 MB.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    try: count = ingest_file(dest)
    except Exception as e: raise HTTPException(400, str(e))
    return {"file": name, "chunks_indexed": count}
@app.get("/api/knowledge/search")
def knowledge_search(q: str):
    return {"query": q, "matches": rag_search(q, 8)}
@app.get("/api/eda/tools")
def tools():
    return eda_status()
@app.post("/api/rtl")
def save_rtl(x: RTL):
    name = Path(x.filename).name
    if not name.endswith((".v", ".sv")): raise HTTPException(400, "Use .v or .sv extension.")
    if len(x.code) > 250000: raise HTTPException(413, "RTL too large.")
    p = ROOT / "workspace" / "rtl" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(x.code, encoding="utf-8")
    return {"saved": str(p.relative_to(ROOT)), "bytes": p.stat().st_size}
@app.post("/api/eda/run/{tool}")
def run_eda(tool: str, filename: str):
    try: return eda_run(tool, filename)
    except (ValueError, FileNotFoundError, RuntimeError) as e: raise HTTPException(400, str(e))
    except Exception as e: raise HTTPException(500, f"EDA execution failed: {type(e).__name__}")
@app.get("/api/sources")
def sources():
    return [
    {"name": "arXiv Computer Science", "url": "https://arxiv.org/search/?query=computer+architecture&searchtype=all"},
    {"name": "OpenAlex", "url": "https://openalex.org/"},
    {"name": "Crossref", "url": "https://www.crossref.org/"},
    {"name": "Google Patents", "url": "https://patents.google.com/"},
    {"name": "Yosys", "url": "https://github.com/YosysHQ/yosys"},
    {"name": "OpenROAD Flow Scripts", "url": "https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts"},
    {"name": "SkyWater SKY130 PDK", "url": "https://github.com/google/skywater-pdk"},
    {"name": "GF180MCU PDK", "url": "https://github.com/google/gf180mcu-pdk"},
    {"name": "Chipyard", "url": "https://chipyard.readthedocs.io/"}]
@app.get("/api/system/status")
def system_status():
    return hardware_status()
@app.post("/api/memory")
def memory_save(x: MemoryNote):
    if len(x.note.strip()) < 2: raise HTTPException(400, "Memory note is too short.")
    return add_memory(x.note)
@app.get("/api/memory")
def memory_search_endpoint(q: str = ""):
    return {"count": len(get_memory()), "matches": search_memory(q) if q else get_memory()[-20:]}
@app.post("/api/security/scan")
def security(x: ScanRequest):
    return security_scan(x.code)
@app.post("/api/projects/build")
def project_build(x: ProjectRequest):
    if x.kind not in ["python-api", "web", "chip-rtl"]: raise HTTPException(400, "Supported kinds: python-api, web, chip-rtl")
    try: return build_project(x.name, x.kind, x.description)
    except ValueError as e: raise HTTPException(409, str(e))
@app.get("/api/capabilities")
def capabilities():
    return {"available": ["multi-agent task planning", "local/cloud LLM connector", "research search", "PDF/TXT/MD knowledge base", "RTL workspace", "EDA tool detection and allowlisted runs", "hardware telemetry when psutil is installed", "local memory notes", "heuristic code security scan", "Python API/web/chip RTL starter generator", "browser voice input when supported"],
            "requires_setup": ["GPU/NPU vendor telemetry", "full semantic vector RAG", "image generation provider", "video understanding provider", "direct PC control permissions", "OpenROAD + PDK + timing libraries", "FPGA board and drivers", "cloud LLM API key"],
            "limits": ["Agents are sequential role-based calls, not 100 independent autonomous agents.", "Chip design output is research/RTL assistance, not fabricated silicon.", "Security scan is heuristic, not a formal audit.", "PC automation is a safe command planner; it does not silently execute arbitrary OS commands."]}
