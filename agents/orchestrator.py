"""Multi-agent coordinator with optional LLM reasoning and persistent business context."""
from backend.database import get_connection, log_activity
from agents.engine import run_agent
from agents.llm import chat, llm_enabled

AGENTS = ["Invoice Agent", "Payment Agent", "Customer Agent", "Supplier Agent", "Task Agent"]


def get_memory(limit=12):
    with get_connection() as conn:
        rows = conn.execute("SELECT memory_key, memory_value FROM business_memory ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()
    return {r["memory_key"]: r["memory_value"] for r in rows}


def route_agents(instruction: str):
    text = instruction.lower()
    selected = []
    mapping = {
        "Invoice Agent": ("invoice", "overdue", "unpaid", "bill"),
        "Payment Agent": ("payment", "paid", "transaction", "collect"),
        "Customer Agent": ("customer", "client", "complaint", "request", "reply"),
        "Supplier Agent": ("supplier", "vendor", "stock", "delivery", "purchase"),
        "Task Agent": ("task", "deadline", "reminder", "schedule", "follow up"),
    }
    for agent, terms in mapping.items():
        if any(term in text for term in terms):
            selected.append(agent)
    return selected or ["Invoice Agent", "Customer Agent", "Task Agent"]


def orchestrate(instruction: str):
    instruction = (instruction or "").strip()
    if not instruction:
        return {"response": "Please enter a business objective.", "agents": [], "llm_used": False}
    selected = route_agents(instruction)
    subresults = [run_agent(agent, instruction) for agent in selected]
    memory = get_memory()
    system = (
        "You are BizAgent, a careful small-business operations coordinator. "
        "Use only the supplied context. Do not claim to send messages, move money, place orders, "
        "or change external systems. Recommend steps and flag actions needing human approval. "
        "Do not invent business records. Be concise and list delegated agent findings."
    )
    user = (
        f"Business instruction: {instruction}\n\nPersistent business notes: {memory}\n\n"
        f"Specialist agent results: {subresults}\n\nCreate a prioritized action plan."
    )
    ai_response = chat(system, user)
    used = bool(ai_response and not ai_response.startswith("LLM provider unavailable"))
    fallback = "\n".join(f"{x['agent']}: {x['response']}" for x in subresults)
    response = ai_response if used else (
        "Multi-agent review completed using local Python workflow rules.\n\n" + fallback +
        "\n\nConfigure BIZAGENT_LLM_API_KEY to enable optional LLM-based planning."
    )
    log_activity("Business Coordinator", "Orchestrated workflow", f"Agents: {', '.join(selected)}; instruction: {instruction[:300]}")
    return {"response": response, "agents": selected, "subresults": subresults, "llm_used": used, "memory_context_items": len(memory)}
