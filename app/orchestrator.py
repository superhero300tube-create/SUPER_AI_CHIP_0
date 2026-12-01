from .agents import choose_agents
from .llm import complete
from .knowledge import search

async def run_team(goal, mode="discovery", use_llm=True):
    team = choose_agents(goal)
    evidence = search(" ".join(goal.split()[:8]), 5)
    context = "\n".join(f"[Local knowledge: {x['source']}] {x['text']}" for x in evidence)
    outputs = []
    for agent in team:
        prompt = f"Project goal: {goal}\nMode: {mode}\nLocal retrieved context:\n{context or 'No local knowledge matches.'}\nPrevious specialist outputs:\n" + "\n\n".join(f"{x['agent']}: {x['output'][:1800]}" for x in outputs[-3:])
        if use_llm:
            try:
                answer = await complete(f"You are {agent.name}, specialist in {agent.specialty}. {agent.instruction} Be technically cautious, cite source titles/URLs when known, mark assumptions.", prompt, 1200)
                status = "model"
            except Exception as e:
                answer = f"LLM call unavailable ({type(e).__name__}). Use the specialist checklist below and configure a local or cloud compatible model.\n" + agent.instruction
                status = "fallback"
        else:
            answer = agent.instruction + " Define inputs, outputs, measurable acceptance criteria and open risks for this goal: " + goal
            status = "offline-template"
        outputs.append({"agent": agent.name, "specialty": agent.specialty, "status": status, "output": answer})
    return {"goal": goal, "mode": mode, "agent_count": len(outputs), "agents": outputs, "retrieved_sources": evidence,
            "validation_warning": "Agent output is a design proposal, not verified silicon. Require independent review, simulation and physical measurements."}
