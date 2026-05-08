"""Agent management API routes."""

from fastapi import APIRouter

from app.orchestrator.dispatcher import task_dispatcher

# Store agent instances for status queries
_agent_registry: dict[str, dict] = {}

router = APIRouter(prefix="/api/agents", tags=["agents"])


def register_agent_info(agent_role: str, info: dict) -> None:
    """Register agent info (called during agent initialization)."""
    _agent_registry[agent_role] = info


def update_agent_info(agent_role: str, updates: dict) -> None:
    """Update agent info."""
    if agent_role in _agent_registry:
        _agent_registry[agent_role].update(updates)


@router.get("")
async def list_agents():
    """List all registered agents with their status."""
    agents = []
    for role, info in _agent_registry.items():
        agents.append({
            "role": role,
            **info,
            "load": task_dispatcher.get_agent_load(role),
            "pending_tasks": task_dispatcher.get_pending_count(role),
        })
    return {"total": len(agents), "agents": agents}


@router.get("/{agent_role}")
async def get_agent(agent_role: str):
    """Get detailed agent status."""
    info = _agent_registry.get(agent_role)
    if not info:
        return {"role": agent_role, "status": "unknown", "error": "Agent not found"}
    return {
        "role": agent_role,
        **info,
        "load": task_dispatcher.get_agent_load(agent_role),
        "pending_tasks": task_dispatcher.get_pending_count(agent_role),
    }
