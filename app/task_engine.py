import json,re,uuid
from pathlib import Path
from xml.sax.saxutils import escape
from .agents import choose_agents
from .eda import run as run_eda
from .extended import build_project,security_scan
from .llm import complete
from .research import search_arxiv
ROOT=Path(__file__).resolve().parent.parent
GEN=ROOT/"workspace"/"generated"
RTL=ROOT/"workspace"/"rtl"
def safe_name(v,fallback="artifact"):
    return (re.sub(r"[^A-Za-z0-9_.-]","-",str(v or "")).strip(".-_")[:64] or fallback)
def parse_plan(raw):
    tick=chr(96);raw=raw.strip().replace(tick*3+"json","").replace(tick*3,"")
    a,b=raw.find("{"),raw.rfind("}")
    if a<0 or b<=a:raise ValueError("Planner returned no JSON")
    data=json.loads(raw[a:b+1])
    if not isinstance(data,dict) or not isinstance(data.get("actions",[]),list):raise ValueError("Invalid plan")
    return data
def heuristic(goal):
    g=goal.lower();actions=[]
    if any(k in g for k in ["diagram","flowchart","block diagram","architecture map"]):
        nodes=[x.strip(" .,:;") for x in re.split(r"\s*(?:->|→|=>|\n)\s*",goal) if x.strip()]
        actions.append({"type":"create_diagram","title":"Project workflow","nodes":(nodes or ["Requirements","Architecture","RTL","Verification","Review"])[:9]})
    if any(k in g for k in ["create project","build project","make website","create website","create api","python api","starter project"]):
        kind="chip-rtl" if any(k in g for k in ["chip","rtl","verilog","fpga"]) else ("python-api" if any(k in g for k in ["api","backend","fastapi"]) else "web")
        actions.append({"type":"create_project","name":"ai-generated-project","kind":kind,"description":goal})
    if any(k in g for k in ["and gate","counter","verilog","systemverilog","rtl code"]):
        if "counter" in g:
            code="module counter #(parameter WIDTH=8)(input wire clk, input wire rst_n, output reg [WIDTH-1:0] count);\\nalways @(posedge clk or negedge rst_n) begin\\nif (!rst_n) count <= 0; else count <= count + 1'b1;\\nend\\nendmodule\\n";fn="counter.v"
        else:
            code="module and_gate(input wire a,input wire b,output wire y); assign y=a&b; endmodule\\n";fn="and_gate.v"
        actions.append({"type":"write_rtl","filename":fn,"code":code})
    if any(k in g for k in ["research","paper","arxiv","literature","latest research"]):actions.append({"type":"research","query":goal[:180]})
    return {"summary":"I prepared a safe execution plan from your request.","actions":actions}
async def make_plan(goal,use_llm):
    if not use_llm:return heuristic(goal)
    system=("Return ONLY JSON with summary, actions, acceptance_criteria. Allowed actions: "
    "create_project(name,kind,description), write_rtl(filename,code), create_diagram(title,nodes), "
    "research(query), run_eda(tool,filename), security_scan(code). Project kind: web/python-api/chip-rtl. "
    "EDA tool: yosys/iverilog/verilator. Max 5 actions. Never request shell commands, arbitrary paths, "
    "downloads, credentials, PC control or deployment. If unclear, actions=[] and ask a concise question in summary.")
    try:
        plan=parse_plan(await complete(system,"User task:\n"+goal+"\nMake a small, executable plan.",2200));plan["actions"]=plan.get("actions",[])[:5];return plan
    except Exception:return heuristic(goal)
def create_diagram(title,nodes):
    clean=[str(x).strip()[:72] for x in nodes if str(x).strip()][:9]
    if len(clean)<2:clean=["Input","Process","Output"]
    w,bh,gap,left=760,58,32,70;height=50+len(clean)*(bh+gap)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{height}" viewBox="0 0 {w} {height}">','<rect width="100%" height="100%" rx="20" fill="#081525"/>',f'<text x="{w/2}" y="32" text-anchor="middle" fill="#eaf6ff" font-family="Arial" font-size="19">{escape(str(title)[:90])}</text>']
    for i,node in enumerate(clean):
        y=52+i*(bh+gap);out.append(f'<rect x="{left}" y="{y}" width="620" height="{bh}" rx="12" fill="#153451" stroke="#35c7d8" stroke-width="2"/>')
        out.append(f'<text x="{w/2}" y="{y+35}" text-anchor="middle" fill="#f1fbff" font-family="Arial" font-size="16">{escape(node)}</text>')
        if i<len(clean)-1:out.append(f'<path d="M {w/2} {y+bh} v {gap-8} m -7 -8 l 7 8 l 7 -8" fill="none" stroke="#74dce8" stroke-width="2"/>')
    out.append("</svg>");folder=GEN/"diagrams";folder.mkdir(parents=True,exist_ok=True)
    name="diagram_"+uuid.uuid4().hex[:10]+".svg";(folder/name).write_text("".join(out),encoding="utf-8")
    return {"file":name,"url":f"/media/diagrams/{name}","nodes":clean}
async def execute_task(goal,use_llm=True):
    task_id=str(uuid.uuid4());team=choose_agents(goal);plan=await make_plan(goal,use_llm)
    results=[];steps=[{"stage":"planning","status":"completed","detail":plan.get("summary","Plan created")}]
    allowed={"create_project","write_rtl","create_diagram","research","run_eda","security_scan"}
    for action in plan.get("actions",[])[:5]:
        if not isinstance(action,dict) or action.get("type") not in allowed:
            results.append({"status":"rejected","reason":"Unsupported action"});continue
        kind=action["type"]
        try:
            if kind=="create_project":
                name=safe_name(action.get("name"),"ai-project");pk=action.get("kind","web")
                if pk not in ("web","python-api","chip-rtl"):raise ValueError("Unsupported project kind")
                r=build_project(name,pk,str(action.get("description",goal))[:2500]);results.append({"action":kind,"status":"completed",**r})
            elif kind=="write_rtl":
                fn=safe_name(action.get("filename"),"design.v")
                if not fn.endswith((".v",".sv")):fn+=".v"
                code=str(action.get("code",""))
                if not code or len(code)>100000 or not re.search(r"\bmodule\b",code):raise ValueError("RTL must contain a module and be under 100 KB")
                RTL.mkdir(parents=True,exist_ok=True);p=RTL/fn;p.write_text(code,encoding="utf-8")
                results.append({"action":kind,"status":"completed","file":f"workspace/rtl/{fn}","bytes":p.stat().st_size})
            elif kind=="create_diagram":results.append({"action":kind,"status":"completed",**create_diagram(action.get("title","Architecture Diagram"),action.get("nodes",[]))})
            elif kind=="research":
                q=str(action.get("query",goal))[:180];results.append({"action":kind,"status":"completed","query":q,"results":await search_arxiv(q,5)})
            elif kind=="run_eda":
                r=run_eda(str(action.get("tool","")),safe_name(action.get("filename"),"design.v"));results.append({"action":kind,"status":"completed" if r.get("passed") else "failed",**r})
            elif kind=="security_scan":results.append({"action":kind,"status":"completed",**security_scan(str(action.get("code",""))[:100000])})
            steps.append({"stage":"execution","status":"completed","detail":kind})
        except Exception as e:
            results.append({"action":kind,"status":"failed","error":f"{type(e).__name__}: {str(e)[:220]}"});steps.append({"stage":"execution","status":"failed","detail":kind})
    done=sum(x.get("status")=="completed" for x in results);failed=sum(x.get("status") in ("failed","rejected") for x in results)
    if not plan.get("actions"):status="needs_details";summary=plan.get("summary","Please clarify the task.")
    elif failed:status="partial" if done else "failed";summary=f"Task {task_id[:8]}: {done} action(s) completed, {failed} failed."
    else:status="completed";summary=f"Task {task_id[:8]} completed: {done} allow-listed action(s) executed."
    steps.append({"stage":"verification","status":"completed" if done and not failed else ("failed" if failed else "pending"),"detail":"Only execution status is confirmed; EDA correctness requires a real tool run."})
    return {"task_id":task_id,"status":status,"summary":summary,"agent_team":[{"id":a.id,"name":a.name,"specialty":a.specialty} for a in team],"steps":steps,"results":results,"acceptance_criteria":plan.get("acceptance_criteria",[]),"limits":["Only allow-listed local actions ran.","Starter files need review and testing.","No arbitrary shell, PC control, GitHub write or deployment was performed."]}
