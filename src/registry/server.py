from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime, timedelta
import asyncio
from rich.console import Console

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.coordination.schemas import AgentFacts, DiscoveryQuery, AgentRole

console = Console()

app = FastAPI(title="Agent Registry Service", description="NANDA-inspired Agent Discovery Layer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

registry: dict[str, AgentFacts] = {}
message_log: list[dict] = []


@app.get("/")
async def root():
    return {"service": "Agent Registry", "status": "operational", "agents_registered": len(registry)}


@app.post("/register")
async def register_agent(agent: AgentFacts) -> dict:
    registry[agent.agent_id] = agent
    console.print(f"[green]Registered agent:[/green] {agent.name} ({agent.role.value}) at {agent.endpoint}")
    return {"status": "registered", "agent_id": agent.agent_id}


@app.delete("/unregister/{agent_id}")
async def unregister_agent(agent_id: str):
    if agent_id not in registry:
        raise HTTPException(status_code=404, detail="Agent not found")
    del registry[agent_id]
    return {"status": "unregistered", "agent_id": agent_id}


@app.post("/heartbeat/{agent_id}")
async def heartbeat(agent_id: str):
    if agent_id not in registry:
        raise HTTPException(status_code=404, detail="Agent not found")
    registry[agent_id].last_heartbeat = datetime.utcnow()
    return {"status": "ok"}


@app.get("/agents")
async def list_agents() -> List[AgentFacts]:
    return list(registry.values())


@app.get("/agent/{agent_id}")
async def get_agent(agent_id: str) -> AgentFacts:
    if agent_id not in registry:
        raise HTTPException(status_code=404, detail="Agent not found")
    return registry[agent_id]


@app.post("/discover")
async def discover_agents(query: DiscoveryQuery) -> List[AgentFacts]:
    """Semantic discovery query - finds agents matching criteria"""
    results = []
    for agent in registry.values():
        if query.role and agent.role != query.role:
            continue
        if query.region and agent.region != query.region:
            continue
        if query.min_reputation and agent.reputation_score < query.min_reputation:
            continue
        if query.capabilities:
            if not any(cap in agent.capabilities for cap in query.capabilities):
                continue
        if query.compliance:
            if not all(comp in agent.compliance for comp in query.compliance):
                continue
        results.append(agent)
    
    console.print(f"[blue]Discovery query:[/blue] Found {len(results)} agents matching criteria")
    return results


@app.get("/discover/capabilities/{capability}")
async def discover_by_capability(capability: str) -> List[AgentFacts]:
    """Quick capability-based discovery"""
    return [a for a in registry.values() if capability.lower() in [c.lower() for c in a.capabilities]]


@app.get("/discover/role/{role}")
async def discover_by_role(role: str) -> List[AgentFacts]:
    """Quick role-based discovery"""
    try:
        agent_role = AgentRole(role.lower())
        return [a for a in registry.values() if a.role == agent_role]
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid role: {role}")


@app.post("/log_message")
async def log_message(message: dict):
    message["logged_at"] = datetime.utcnow().isoformat()
    message_log.append(message)
    return {"status": "logged"}


@app.get("/messages")
async def get_messages(limit: int = 100) -> List[dict]:
    return message_log[-limit:]


@app.get("/graph")
async def get_agent_graph() -> dict:
    """Returns graph representation of registered agents and their relationships"""
    nodes = []
    edges = []
    
    for agent in registry.values():
        nodes.append({
            "id": agent.agent_id,
            "name": agent.name,
            "role": agent.role.value,
            "region": agent.region,
            "capabilities": agent.capabilities
        })
    
    for msg in message_log:
        if "sender_id" in msg and "receiver_id" in msg:
            edges.append({
                "source": msg["sender_id"],
                "target": msg["receiver_id"],
                "type": msg.get("intent", "message")
            })
    
    return {"nodes": nodes, "edges": edges}


@app.get("/health")
async def health_check():
    stale_threshold = datetime.utcnow() - timedelta(minutes=5)
    healthy_agents = sum(1 for a in registry.values() if a.last_heartbeat > stale_threshold)
    return {
        "status": "healthy",
        "total_agents": len(registry),
        "healthy_agents": healthy_agents,
        "stale_agents": len(registry) - healthy_agents
    }


async def cleanup_stale_agents():
    """Background task to remove stale agents"""
    while True:
        await asyncio.sleep(60)
        stale_threshold = datetime.utcnow() - timedelta(minutes=10)
        stale = [aid for aid, a in registry.items() if a.last_heartbeat < stale_threshold]
        for aid in stale:
            console.print(f"[yellow]Removing stale agent:[/yellow] {registry[aid].name}")
            del registry[aid]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
