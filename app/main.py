import httpx
from fastapi import FastAPI,HTTPException,UploadFile,File
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from pathlib import Path
from typing import Literal
import base64,datetime,uuid
from .agents import AGENTS
from .orchestrator import run_team
from .research import search_arxiv
from .knowledge import ingest_file,search as rag_search
from .eda import status as eda_status,run as eda_run
from .extended import hardware_status,add_memory,search_memory,security_scan,build_project,get_memory
from .llm import complete_messages,generate_image
from .task_engine import execute_task
ROOT=Path(__file__).resolve().parent.parent
GENERATED=ROOT/"workspace"/"generated"
GENERATED.mkdir(parents=True,exist_ok=True)
(GENERATED/"images").mkdir(parents=True,exist_ok=True)
app=FastAPI(title="SUPER AI CHIP 0 Advanced",version="2.0.0")
app.mount("/static",StaticFiles(directory=str(ROOT/"static")),name="static")
app.mount("/media",StaticFiles(directory=str(GENERATED)),name="media")
class Task(BaseModel):
    goal:str
    mode:str="discovery"
    use_llm:bool=True
class MemoryNote(BaseModel): note:str
class ScanRequest(BaseModel): code:str
class ProjectRequest(BaseModel):
    name:str
    kind:str="python-api"
    description:str=""
class RTL(BaseModel):
    filename:str="design.v"
    code:str
class ChatTurn(BaseModel):
    role:Literal["user","assistant"]
    content:str
class ChatRequest(BaseModel):
    message:str
    history:list[ChatTurn]=Field(default_factory=list)
    attachments:list[str]=Field(default_factory=list)
    task_mode:bool=False
    use_llm:bool=True
class ImageRequest(BaseModel):
    prompt:str
    size:str="1024x1024"
class DiagramRequest(BaseModel):
    title:str="Architecture Diagram"
    nodes:list[str]
@app.get("/",response_class=HTMLResponse)
def home():return (ROOT/"static"/"index.html").read_text(encoding="utf-8")
@app.get("/api/health")
def health():
    return {"status":"ok","edition":"Chat + Task Executor","version":"2.0.0","agents":len(AGENTS),"modules":["chat","task-executor","image-generation-provider-hook","svg-diagrams","hardware-monitor","memory","security-scan","project-builder","research","chip-design"]}
@app.get("/api/agents")
def agents():return [{"id":a.id,"name":a.name,"specialty":a.specialty} for a in AGENTS]
@app.post("/api/chat")
async def chat(x:ChatRequest):
    message=x.message.strip()
    if not message:raise HTTPException(400,"Please type a message.")
    if len(message)>12000:raise HTTPException(413,"Message is too long (maximum 12,000 characters).")
    if len(x.attachments)>4:raise HTTPException(400,"Attach up to 4 images at a time.")
    if x.task_mode:
        result=await execute_task(message,x.use_llm)
        return {"reply":result["summary"],"task":result,"mode":"task"}
    messages=[]
    for turn in x.history[-12:]:
        if turn.content:messages.append({"role":turn.role,"content":turn.content[:5000]})
    if x.attachments:
        content=[{"type":"text","text":message}]
        for item in x.attachments:
            if not item.startswith("data:image/") or len(item)>7000000:raise HTTPException(400,"Only image data URLs under 5 MB are supported.")
            content.append({"type":"image_url","image_url":{"url":item,"detail":"auto"}})
        messages.append({"role":"user","content":content})
    else:messages.append({"role":"user","content":message})
    if x.use_llm:
        try:
            reply=await complete_messages("You are SUPER AI CHIP 0, a practical engineering and creative assistant. LANGUAGE RULE: Reply in the same language and script the user used most recently. Support Marathi in Devanagari and Romanized Marathi, Hindi in Devanagari and Romanized Hindi, English, and natural Marathi-Hindi-English Hinglish. If the user asks to speak Marathi, continue in Marathi until asked otherwise. Help with software projects, CPU/GPU/NPU architecture, Verilog/SystemVerilog, research, diagrams and image analysis. Be honest about what tools you ran. Never claim GitHub edits, deployment, PC commands or hardware verification without explicit tool evidence. Task Mode executes only safe allow-listed project, RTL, research and diagram actions. Never invent research citations or silicon measurements.",messages,1800)
            return {"reply":reply,"mode":"chat","vision_used":bool(x.attachments)}
        except Exception as e:
            if isinstance(e, httpx.HTTPStatusError):
                status=e.response.status_code
                try:
                    detail=e.response.json().get("error",{}).get("message","")
                except Exception:
                    detail=""
                return {"reply":f"Gemini API error HTTP {status}: {str(detail)[:220] or e.response.reason_phrase}. Check the API key, model ID, and Gemini API access in Render Environment.","mode":"offline","vision_used":False}
            return {"reply":f"Gemini connection failed ({type(e).__name__}). Check Render Environment settings. Task Mode still supports built-in safe project/RTL/diagram actions.","mode":"offline","vision_used":False}
    return {"reply":"Offline mode is enabled. Switch to Task Mode for built-in project, RTL, research and diagram actions. Open-ended AI conversation and photo understanding require a configured LLM endpoint.","mode":"offline","vision_used":False}
@app.post("/api/images/generate")
async def image_create(x:ImageRequest):
    if len(x.prompt.strip())<4:raise HTTPException(400,"Please describe the image.")
    if x.size not in ("1024x1024","1536x1024","1024x1536"):raise HTTPException(400,"Unsupported image size.")
    try:
        data=await generate_image(x.prompt,x.size);item=(data.get("data") or [{}])[0];encoded=item.get("b64_json")
        if not encoded:raise RuntimeError("Provider returned no base64 image. Use a provider that returns b64_json.")
        raw=base64.b64decode(encoded,validate=True)
        if len(raw)>15*1024*1024:raise RuntimeError("Generated image exceeds 15 MB.")
        name="image_"+uuid.uuid4().hex[:12]+".png";(GENERATED/"images"/name).write_bytes(raw)
        return {"status":"completed","url":f"/media/images/{name}","file":name,"model":data.get("model")}
    except Exception as e:raise HTTPException(502,f"Image generation unavailable: {type(e).__name__}: {str(e)[:220]}")
@app.post("/api/diagrams")
def diagram_create(x:DiagramRequest):
    from .task_engine import create_diagram
    if len(x.nodes)<2 or len(x.nodes)>9:raise HTTPException(400,"A diagram needs 2 to 9 nodes.")
    return {"status":"completed",**create_diagram(x.title,x.nodes)}
@app.post("/api/tasks")
async def tasks(x:Task):
    if len(x.goal.strip())<8:raise HTTPException(400,"Please enter a more detailed engineering goal.")
    result=await run_team(x.goal,x.mode,x.use_llm)
    result["task_id"]=str(uuid.uuid4());result["created_at"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
    return result
@app.get("/api/research")
async def research(q:str,limit:int=8):
    if len(q.strip())<3:raise HTTPException(400,"Search query too short.")
    try:return {"query":q,"results":await search_arxiv(q,limit)}
    except Exception as e:raise HTTPException(502,f"Research source unavailable: {type(e).__name__}")
@app.post("/api/knowledge/upload")
async def upload(file:UploadFile=File(...)):
    name=Path(file.filename or "upload.txt").name
    if Path(name).suffix.lower() not in [".pdf",".txt",".md"]:raise HTTPException(400,"Only PDF, TXT, MD accepted.")
    data=await file.read()
    if len(data)>25*1024*1024:raise HTTPException(413,"Maximum upload is 25 MB.")
    dest=ROOT/"data"/"knowledge"/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    try:count=ingest_file(dest)
    except Exception as e:raise HTTPException(400,str(e))
    return {"file":name,"chunks_indexed":count}
@app.get("/api/knowledge/search")
def knowledge_search(q:str):return {"query":q,"matches":rag_search(q,8)}
@app.get("/api/eda/tools")
def tools():return eda_status()
@app.post("/api/rtl")
def save_rtl(x:RTL):
    name=Path(x.filename).name
    if not name.endswith((".v",".sv")):raise HTTPException(400,"Use .v or .sv extension.")
    if len(x.code)>250000:raise HTTPException(413,"RTL too large.")
    p=ROOT/"workspace"/"rtl"/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(x.code,encoding="utf-8")
    return {"saved":str(p.relative_to(ROOT)),"bytes":p.stat().st_size}
@app.post("/api/eda/run/{tool}")
def run_eda_endpoint(tool:str,filename:str):
    try:return eda_run(tool,filename)
    except (ValueError,FileNotFoundError,RuntimeError) as e:raise HTTPException(400,str(e))
    except Exception as e:raise HTTPException(500,f"EDA execution failed: {type(e).__name__}")
@app.get("/api/sources")
def sources():
    return [{"name":"arXiv Computer Science","url":"https://arxiv.org/search/?query=computer+architecture&searchtype=all"},{"name":"OpenAlex","url":"https://openalex.org/"},{"name":"Crossref","url":"https://www.crossref.org/"},{"name":"Google Patents","url":"https://patents.google.com/"},{"name":"Yosys","url":"https://github.com/YosysHQ/yosys"},{"name":"OpenROAD Flow Scripts","url":"https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts"},{"name":"SkyWater SKY130 PDK","url":"https://github.com/google/skywater-pdk"},{"name":"GF180MCU PDK","url":"https://github.com/google/gf180mcu-pdk"},{"name":"Chipyard","url":"https://chipyard.readthedocs.io/"}]
@app.get("/api/system/status")
def system_status():return hardware_status()
@app.post("/api/memory")
def memory_save(x:MemoryNote):
    if len(x.note.strip())<2:raise HTTPException(400,"Memory note is too short.")
    return add_memory(x.note)
@app.get("/api/memory")
def memory_search_endpoint(q:str=""):return {"count":len(get_memory()),"matches":search_memory(q) if q else get_memory()[-20:]}
@app.post("/api/security/scan")
def security(x:ScanRequest):return security_scan(x.code)
@app.post("/api/projects/build")
def project_build(x:ProjectRequest):
    if x.kind not in ["python-api","web","chip-rtl"]:raise HTTPException(400,"Supported kinds: python-api, web, chip-rtl")
    try:return build_project(x.name,x.kind,x.description)
    except ValueError as e:raise HTTPException(409,str(e))
@app.get("/api/capabilities")
def capabilities():
    return {"available":["21 specialist roles","AI chat API","image attachments and vision pass-through","safe allow-listed task execution","project starter generator","RTL file creation","local SVG diagrams","arXiv research action","EDA tool detection and allowlisted runs","PDF/TXT/MD knowledge base","hardware telemetry when psutil is installed","heuristic code security scan"],"requires_setup":["LLM_BASE_URL, LLM_API_KEY and LLM_MODEL for AI chat/task planning","IMAGE_API_KEY and IMAGE_MODEL for generated images","vision-capable LLM for photo understanding","Yosys/iverilog/Verilator installed for RTL verification","OpenROAD + PDK + timing libraries","FPGA board and drivers"],"limits":["Agent roles are not 21 independent AI models.","Task executor only runs allow-listed actions; no arbitrary shell/PC control.","Starter project generation needs review and further coding before production.","SVG diagrams are generated locally; photorealistic image generation requires a configured provider.","Research/RTL output is not tapeout-ready silicon."]}
