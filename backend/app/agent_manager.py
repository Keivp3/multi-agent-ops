"""Agent lifecycle manager - initializes, registers, and manages all agents."""

import asyncio
from typing import Any, Optional

from app.agents.alert_agent import AlertAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.base import BaseAgent
from app.agents.data_agent import DataAgent
from app.agents.quality_agent import QualityAgent
from app.agents.report_agent import ReportAgent
from app.api.routes.agents import register_agent_info, update_agent_info
from app.api.routes.alerts import record_alert
from app.api.routes.reports import store_report
from app.core.message_bus import message_bus
from app.models.task import Task, TaskResult
from app.orchestrator.dispatcher import task_dispatcher
from app.orchestrator.engine import workflow_engine
from app.api.websocket import ws_manager


class AgentManager:
    """Manages the lifecycle of all agents in the system."""

    def __init__(self):
        self._agents: dict[str, BaseAgent] = {}

    async def initialize(self) -> None:
        """Initialize all agents and register them with the dispatcher."""
        # Create agents
        agents = [
            DataAgent(),
            QualityAgent(),
            AnalysisAgent(),
            ReportAgent(),
            AlertAgent(),
        ]

        # Connect message bus
        await message_bus.connect()

        for agent in agents:
            await agent.initialize()
            self._agents[agent.info.role] = agent

            # Register agent info for API
            register_agent_info(agent.info.role, {
                "name": agent.info.name,
                "role": agent.info.role,
                "status": agent.info.status.value,
                "tools": agent.info.tools,
                "completed_tasks": agent.info.completed_tasks,
                "failed_tasks": agent.info.failed_tasks,
            })

            # Register handler with dispatcher
            task_dispatcher.register_agent(
                agent.info.role,
                self._create_agent_handler(agent),
                max_concurrent=agent.info.max_concurrent_tasks,
            )

        # Wire workflow engine to WebSocket
        workflow_engine.register_listener(self)

        print(f"Initialized {len(agents)} agents: {[a.info.role for a in agents]}")

    def _create_agent_handler(self, agent: BaseAgent):
        """Create a handler function for an agent."""
        async def handle_task(task: Task) -> TaskResult:
            # Update agent status
            update_agent_info(agent.info.role, {
                "status": "busy",
                "current_task_id": task.id,
            })

            # Broadcast task start via WebSocket
            await ws_manager.broadcast("task_started", {
                "task_id": task.id,
                "agent_role": agent.info.role,
                "task_title": task.title,
            })

            # Execute the task
            result = await agent.run(task)

            # Update agent status
            update_agent_info(agent.info.role, {
                "status": "idle",
                "current_task_id": None,
                "completed_tasks": agent.info.completed_tasks,
                "failed_tasks": agent.info.failed_tasks,
            })

            # Store report if applicable
            if agent.info.role == "report_agent" and result.data:
                from app.models.report import Report
                report_data = result.data
                if isinstance(report_data, dict):
                    try:
                        report = Report(**report_data)
                        store_report(report)
                    except Exception:
                        pass

            # Record alerts if applicable
            if agent.info.role == "alert_agent" and result.data:
                alerts = result.data.get("alerts", [])
                for alert in alerts:
                    record_alert(alert)

            # Broadcast completion
            await ws_manager.broadcast("task_completed", {
                "task_id": task.id,
                "agent_role": agent.info.role,
                "status": result.status.value,
                "summary": result.summary,
                "need_review": result.need_review,
            })

            return result

        return handle_task

    def get_agent(self, role: str) -> Optional[BaseAgent]:
        """Get an agent by role."""
        return self._agents.get(role)

    def get_all_agents(self) -> dict[str, BaseAgent]:
        """Get all agents."""
        return dict(self._agents)

    async def shutdown(self) -> None:
        """Shutdown all agents and connections."""
        await message_bus.disconnect()

    # Workflow event listener
    def on_workflow_event(self, event: str, data: dict[str, Any]) -> None:
        """Handle workflow events and broadcast via WebSocket."""
        try:
            # Schedule async broadcast in the event loop
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(
                    ws_manager.broadcast(f"workflow_{event}", data)
                )
        except Exception:
            pass


# Global singleton
agent_manager = AgentManager()
