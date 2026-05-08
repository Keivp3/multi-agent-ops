"""FastAPI application entry point for the multi-agent ops system."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.agent_manager import agent_manager
from app.api.routes import agents, alerts, reports, tasks, workflows
from app.api.websocket import websocket_handler
from app.config import settings
from app.orchestrator.scheduler import scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown."""
    # Startup
    os.makedirs(settings.report_dir, exist_ok=True)
    os.makedirs(settings.log_dir, exist_ok=True)

    await agent_manager.initialize()
    scheduler.start()

    print(f"System initialized. API available at http://{settings.server_host}:{settings.server_port}")
    print(f"Agents: {list(agent_manager.get_all_agents().keys())}")

    yield

    # Shutdown
    scheduler.shutdown()
    await agent_manager.shutdown()
    print("System shutdown complete.")


app = FastAPI(
    title="Multi-Agent Ops System",
    description="Multi-agent collaborative operations automation system for data reporting and analysis",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(tasks.router)
app.include_router(agents.router)
app.include_router(workflows.router)
app.include_router(reports.router)
app.include_router(alerts.router)


# WebSocket endpoint
@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket_handler(websocket)


# Health check
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.app_name,
        "debug": settings.debug,
        "agents": list(agent_manager.get_all_agents().keys()),
        "scheduler_running": scheduler.is_running(),
        "websocket_connections": len(app.state.__dict__.get("ws_connections", [])),
    }


# Dashboard summary
@app.get("/api/dashboard")
async def dashboard():
    """Get dashboard summary data."""
    from app.orchestrator.dispatcher import task_dispatcher
    from app.orchestrator.engine import workflow_engine

    tasks_list = list(workflow_engine._tasks.values())
    workflows_list = workflow_engine.list_workflows()

    task_statuses = {}
    for t in tasks_list:
        task_statuses[t.status.value] = task_statuses.get(t.status.value, 0) + 1

    return {
        "total_tasks": len(tasks_list),
        "total_workflows": len(workflows_list),
        "task_statuses": task_statuses,
        "active_workflows": sum(1 for w in workflows_list if w.status.value == "running"),
        "dispatcher": task_dispatcher.get_status(),
        "agents": [
            agent_manager.get_agent(role).get_status()
            for role in agent_manager.get_all_agents()
        ],
    }
