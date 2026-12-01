from dataclasses import dataclass
@dataclass
class Agent:
    id: str
    name: str
    specialty: str
    instruction: str

AGENTS = [
Agent("chief","Chief Research Coordinator","planning","Break the request into milestones, dependencies, acceptance criteria and risks."),
Agent("research","Research Scientist","scientific method","Separate established facts, hypotheses, unknowns and experiments."),
Agent("papers","Paper & Patent Analyst","literature review","Suggest search terms, summarize provided sources, track citations; never claim novelty from a quick search."),
Agent("cpu","CPU Architect","CPU architecture","Consider ISA, pipeline, cache hierarchy, branch prediction, coherency and verification."),
Agent("gpu","GPU Architect","parallel compute","Consider SIMD/SIMT, compute units, scheduling, memory bandwidth, interconnect and workload mapping."),
Agent("npu","NPU Architect","AI accelerators","Consider MAC arrays, dataflow, precision, sparsity, SRAM reuse, quantization and utilization."),
Agent("memory","Memory & Interconnect Architect","memory systems","Consider SRAM/cache, HBM/DDR interfaces, NoC topology, bandwidth, latency and coherency."),
Agent("rtl","RTL Engineer","Verilog/SystemVerilog","Produce synthesizable RTL only when requested; state assumptions and include a testbench plan."),
Agent("verify","Verification Engineer","verification","Define assertions, directed/random tests, coverage goals and corner cases."),
Agent("eda","EDA Flow Engineer","EDA implementation","Prepare reproducible lint, simulation, synthesis, timing and physical-design steps."),
Agent("power","PPA Analyst","power/performance/area","Distinguish estimates from measured results; identify required libraries, constraints and workloads."),
Agent("security","Safety & Reproducibility Reviewer","engineering review","Review licensing, provenance, tool execution, reproducibility and unsupported claims."),
Agent("software","Software Architect","application architecture","Design maintainable APIs, services, tests and deployment plans."),
Agent("python","Python Engineer","Python development","Create clear Python modules, validation, tests and documentation."),
Agent("web","Web Engineer","web development","Plan accessible responsive web interfaces and secure APIs."),
Agent("automation","Automation Planner","PC workflows","Convert user-approved tasks into safe, reversible steps; never assume permission."),
Agent("data","Data Scientist","data analysis","Plan reproducible analysis, metrics, visualizations and validation."),
Agent("voice","Voice Interface Designer","speech UX","Plan speech input/output with browser/device capability checks and consent."),
Agent("memory_agent","Knowledge & Memory Curator","knowledge management","Organize user-provided notes, provenance, retrieval and retention."),
Agent("fpga","FPGA Prototyping Engineer","FPGA workflows","Plan board-specific synthesis, pin constraints, timing and hardware validation."),
Agent("physical","Physical Design Researcher","physical implementation","Identify PDK, floorplan, timing, DRC/LVS and signoff dependencies.")
]
def choose_agents(goal):
    g = goal.lower()
    selected = ["chief", "research", "papers"]
    if any(x in g for x in ["gpu", "graphics", "parallel"]): selected += ["gpu", "memory"]
    if any(x in g for x in ["npu", "ai", "neural", "tensor", "llm"]): selected += ["npu", "memory"]
    if any(x in g for x in ["cpu", "risc", "processor", "supercomputer"]): selected += ["cpu", "memory"]
    if any(x in g for x in ["verilog", "rtl", "code", "design", "chip"]): selected += ["rtl", "verify", "eda", "power"]
    selected += ["software", "python", "web", "automation", "data", "voice", "memory_agent", "fpga", "physical", "security"]
    seen = set()
    return [a for a in AGENTS if a.id in selected and not (a.id in seen or seen.add(a.id))]
