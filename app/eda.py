import shutil, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
TOOLS = ["yosys", "iverilog", "vvp", "verilator", "openroad", "klayout", "ngspice"]
def status():
    return [{"tool": t, "installed": bool(shutil.which(t))} for t in TOOLS]
def run(tool, filename):
    allowed = {"yosys": "yosys", "iverilog": "iverilog", "verilator": "verilator"}
    if tool not in allowed: raise ValueError("Only yosys, iverilog and verilator are enabled in this starter.")
    exe = shutil.which(allowed[tool])
    if not exe: raise RuntimeError(f"{tool} is not installed or not on PATH.")
    p = (ROOT / "workspace" / "rtl" / Path(filename).name).resolve()
    if not p.exists() or p.suffix not in [".v", ".sv"] or ROOT not in p.parents: raise FileNotFoundError("RTL file not found.")
    if tool == "yosys": cmd = [exe, "-p", f"read_verilog -sv {p}; hierarchy -auto-top; proc; opt; stat"]
    elif tool == "iverilog": cmd = [exe, "-g2012", "-tnull", str(p)]
    else: cmd = [exe, "--lint-only", "-Wall", str(p)]
    x = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=90)
    return {"tool": tool, "returncode": x.returncode, "passed": x.returncode == 0, "stdout": x.stdout[-10000:], "stderr": x.stderr[-10000:],
            "warning": "Lint/synthesis success does not prove functionality, PPA, manufacturability or silicon performance."}
