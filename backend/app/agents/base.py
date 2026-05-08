"""Base agent abstract class for all specialized agents."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from app.core.llm import BaseLLM, create_llm
from app.core.memory import AgentMemory
from app.core.tools import Tool, tool_registry
from app.models.agent import AgentInfo, AgentStatus
from app.models.task import Task, TaskResult, TaskStatus
from app.core.message_bus import message_bus


class BaseAgent(ABC):
    """Abstract base class for all agents in the system."""

    def __init__(self, agent_id: Optional[str] = None,
                 llm: Optional[BaseLLM] = None):
        self.info = AgentInfo(
            id=agent_id or self._generate_id(),
            name=self.__class__.__name__,
            role=self._get_role(),
            description=self._get_description(),
            tools=self._get_tool_names(),
            llm_required=self._requires_llm(),
        )
        self.memory = AgentMemory(agent_id=self.info.id)
        self.llm = llm or (create_llm() if self._requires_llm() else None)
        self._tools: list[Tool] = []
        self._running = False

    @abstractmethod
    def _get_role(self) -> str:
        """Return the agent's role identifier."""
        ...

    def _get_description(self) -> str:
        """Return the agent's description."""
        return ""

    def _get_tool_names(self) -> list[str]:
        """Return list of tool names this agent uses."""
        return []

    def _requires_llm(self) -> bool:
        """Whether this agent requires an LLM."""
        return False

    def _generate_id(self) -> str:
        """Generate a unique agent ID."""
        import uuid
        return f"{self._get_role()}_{uuid.uuid4().hex[:8]}"

    async def initialize(self) -> None:
        """Initialize the agent (load tools, connect to services, etc.)."""
        tool_names = self._get_tool_names()
        self._tools = tool_registry.get_by_names(tool_names)

        # Register with message bus
        channel = f"agent:{self.info.role}"
        await message_bus.subscribe(channel, self._handle_message)

        self.info.status = AgentStatus.IDLE
        self.info.registered_at = datetime.utcnow()

    async def run(self, task: Task) -> TaskResult:
        """Execute a task and return the result.

        Args:
            task: The task to execute.

        Returns:
            The task result.
        """
        self._running = True
        self.info.status = AgentStatus.BUSY
        self.info.current_task_id = task.id
        self.info.active_task_count += 1

        try:
            result = await self._execute(task)
            if result.status == TaskStatus.COMPLETED:
                self.info.completed_tasks += 1
            elif result.status == TaskStatus.FAILED:
                self.info.failed_tasks += 1
            return result
        except Exception as e:
            self.info.failed_tasks += 1
            return TaskResult(
                status=TaskStatus.FAILED,
                error=str(e),
            )
        finally:
            self._running = False
            self.info.status = AgentStatus.IDLE
            self.info.current_task_id = None
            self.info.active_task_count -= 1
            self.info.last_heartbeat = datetime.utcnow()

    @abstractmethod
    async def _execute(self, task: Task) -> TaskResult:
        """Internal task execution logic. Override in subclasses."""
        ...

    async def _handle_message(self, message: dict[str, Any]) -> None:
        """Handle incoming messages from other agents via message bus."""
        self.memory.add_short_term(
            key=f"message_from_{message.get('source', 'unknown')}",
            content=message,
        )

    async def communicate(self, target_agent: str,
                           message: dict[str, Any]) -> None:
        """Send a message to another agent via the message bus."""
        await message_bus.send_to_agent(target_agent, {
            **message,
            "source": self.info.role,
        })

    def get_status(self) -> dict[str, Any]:
        """Get agent status information."""
        return {
            "id": self.info.id,
            "name": self.info.name,
            "role": self.info.role,
            "status": self.info.status,
            "current_task": self.info.current_task_id,
            "completed_tasks": self.info.completed_tasks,
            "failed_tasks": self.info.failed_tasks,
            "active_tasks": self.info.active_task_count,
            "tools": self._get_tool_names(),
            "last_heartbeat": self.info.last_heartbeat.isoformat(),
        }

    async def _call_llm(self, prompt: str, system_prompt: Optional[str] = None,
                         **kwargs) -> str:
        """Call the LLM with a prompt."""
        if not self.llm:
            raise RuntimeError(f"Agent {self.info.role} does not have an LLM configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return await self.llm.chat(messages, **kwargs)
