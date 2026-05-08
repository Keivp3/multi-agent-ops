"""Task dispatcher for routing tasks to the appropriate agents."""

import asyncio
from datetime import datetime
from typing import Any, Callable, Optional

from app.models.task import Task, TaskPriority, TaskStatus


class TaskDispatcher:
    """Dispatches tasks to agents based on role and load."""

    def __init__(self):
        self._agent_handlers: dict[str, Callable] = {}
        self._pending_tasks: list[Task] = []
        self._running_tasks: dict[str, Task] = {}
        self._agent_load: dict[str, int] = {}
        self._task_callbacks: dict[str, list[Callable]] = {}

    def register_agent(self, agent_role: str, handler: Callable,
                       max_concurrent: int = 3) -> None:
        """Register an agent's task handler.

        Args:
            agent_role: The role identifier for the agent.
            handler: Async callable that takes a Task and returns a TaskResult.
            max_concurrent: Maximum concurrent tasks for this agent.
        """
        self._agent_handlers[agent_role] = handler
        self._agent_load[agent_role] = 0

    def unregister_agent(self, agent_role: str) -> None:
        """Unregister an agent."""
        self._agent_handlers.pop(agent_role, None)
        self._agent_load.pop(agent_role, None)

    def on_task_complete(self, task_id: str, callback: Callable) -> None:
        """Register a callback for when a task completes."""
        if task_id not in self._task_callbacks:
            self._task_callbacks[task_id] = []
        self._task_callbacks[task_id].append(callback)

    async def dispatch(self, task: Task) -> None:
        """Dispatch a task to the appropriate agent.

        If no agent handler is registered for the task's agent_role,
        the task is queued.
        """
        if task.agent_role not in self._agent_handlers:
            self._pending_tasks.append(task)
            return

        handler = self._agent_handlers[task.agent_role]
        max_load = 3  # default max concurrent

        # Check if agent has capacity
        if self._agent_load.get(task.agent_role, 0) >= max_load:
            self._pending_tasks.append(task)
            return

        self._agent_load[task.agent_role] = self._agent_load.get(task.agent_role, 0) + 1
        self._running_tasks[task.id] = task

        task.mark_running()

        try:
            if asyncio.iscoroutinefunction(handler):
                result = await handler(task)
            else:
                result = await asyncio.to_thread(handler, task)

            task.result = result
            if result.need_review:
                task.status = TaskStatus.PENDING_REVIEW
            elif result.status == TaskStatus.FAILED:
                task.status = TaskStatus.FAILED
            else:
                task.status = TaskStatus.COMPLETED
            task.updated_at = datetime.utcnow()

        except Exception as e:
            task.mark_failed(str(e))

        finally:
            self._agent_load[task.agent_role] = max(
                self._agent_load.get(task.agent_role, 1) - 1, 0
            )
            self._running_tasks.pop(task.id, None)

            # Fire callbacks
            callbacks = self._task_callbacks.pop(task.id, [])
            for cb in callbacks:
                try:
                    if asyncio.iscoroutinefunction(cb):
                        await cb(task)
                    else:
                        cb(task)
                except Exception as e:
                    print(f"Task callback error: {e}")

            # Process next pending task for this agent
            await self._process_pending_queue(task.agent_role)

    async def _process_pending_queue(self, agent_role: str) -> None:
        """Process the next pending task for a given agent."""
        for i, ptask in enumerate(self._pending_tasks):
            if ptask.agent_role == agent_role:
                self._pending_tasks.pop(i)
                await self.dispatch(ptask)
                break

    async def dispatch_workflow_node(self, node: Any) -> Optional[Task]:
        """Create and dispatch a task from a workflow node.

        This is used as the task_generator in WorkflowEngine.execute_workflow.
        """
        task = Task(
            title=node.label,
            task_type=node.node_type,
            agent_role=node.agent_role,
            input_data=node.task_config,
            priority=TaskPriority.MEDIUM,
        )
        if node.need_review:
            task.result.need_review = True

        await self.dispatch(task)
        return task

    def get_agent_load(self, agent_role: str) -> int:
        """Get the current load for an agent."""
        return self._agent_load.get(agent_role, 0)

    def get_pending_count(self, agent_role: Optional[str] = None) -> int:
        """Get count of pending tasks."""
        if agent_role:
            return sum(1 for t in self._pending_tasks if t.agent_role == agent_role)
        return len(self._pending_tasks)

    def get_status(self) -> dict[str, Any]:
        """Get dispatcher status summary."""
        return {
            "pending_tasks": len(self._pending_tasks),
            "running_tasks": len(self._running_tasks),
            "agent_loads": dict(self._agent_load),
            "registered_agents": list(self._agent_handlers.keys()),
        }


# Global singleton
task_dispatcher: TaskDispatcher = TaskDispatcher()
