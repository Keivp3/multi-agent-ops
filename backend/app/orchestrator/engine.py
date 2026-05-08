"""DAG-based workflow engine for task orchestration."""

import asyncio
from datetime import datetime
from typing import Any, Optional

from app.models.task import Task, TaskStatus
from app.models.workflow import (
    Workflow,
    WorkflowEdge,
    WorkflowNode,
    WorkflowStatus,
)


class WorkflowEngine:
    """DAG-driven workflow engine that manages task execution order."""

    def __init__(self):
        self._workflows: dict[str, Workflow] = {}
        self._tasks: dict[str, Task] = {}
        self._node_status: dict[str, dict[str, Any]] = {}
        self._listeners: list[Any] = []

    def register_listener(self, listener: Any) -> None:
        """Register a workflow event listener."""
        self._listeners.append(listener)

    def _notify(self, event: str, data: dict[str, Any]) -> None:
        """Notify all listeners of a workflow event."""
        for listener in self._listeners:
            try:
                listener.on_workflow_event(event, data)
            except Exception as e:
                print(f"Listener error: {e}")

    # --- Workflow lifecycle ---

    def create_workflow(self, name: str, description: Optional[str] = None,
                        created_by: Optional[str] = None) -> Workflow:
        """Create a new workflow."""
        workflow = Workflow(
            name=name,
            description=description,
            created_by=created_by,
        )
        self._workflows[workflow.id] = workflow
        self._notify("workflow_created", {"workflow_id": workflow.id, "name": name})
        return workflow

    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """Get a workflow by ID."""
        return self._workflows.get(workflow_id)

    def list_workflows(self) -> list[Workflow]:
        """List all workflows."""
        return list(self._workflows.values())

    # --- Node management ---

    def add_node(self, workflow_id: str, node: WorkflowNode) -> Optional[Workflow]:
        """Add a node to a workflow."""
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            return None
        workflow.add_node(node)
        return workflow

    def add_edge(self, workflow_id: str, source_id: str, target_id: str,
                 condition: Optional[str] = None) -> Optional[Workflow]:
        """Add an edge between two nodes."""
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            return None
        workflow.add_edge(source_id, target_id, condition)
        return workflow

    # --- Topological sort and execution ---

    def _topological_sort(self, workflow: Workflow) -> list[WorkflowNode]:
        """Topological sort of DAG nodes."""
        in_degree: dict[str, int] = {}
        adj: dict[str, list[str]] = {}

        for node in workflow.nodes:
            in_degree[node.id] = 0
            adj[node.id] = []

        for edge in workflow.edges:
            adj[edge.source_id].append(edge.target_id)
            in_degree[edge.target_id] = in_degree.get(edge.target_id, 0) + 1

        queue = [n.id for n in workflow.nodes if in_degree.get(n.id, 0) == 0]
        sorted_nodes = []
        node_map = {n.id: n for n in workflow.nodes}

        while queue:
            node_id = queue.pop(0)
            if node_id in node_map:
                sorted_nodes.append(node_map[node_id])
            for neighbor in adj.get(node_id, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return sorted_nodes

    def _get_ready_nodes(self, workflow: Workflow) -> list[WorkflowNode]:
        """Get nodes whose dependencies are all satisfied."""
        ready = []
        for node in workflow.nodes:
            if self._node_status.get(node.id, {}).get("status") in ("completed", "skipped"):
                continue
            upstream = workflow.get_upstream_nodes(node.id)
            if not upstream or all(
                self._node_status.get(u.id, {}).get("status") == "completed"
                for u in upstream
            ):
                ready.append(node)
        return ready

    # --- Workflow execution ---

    async def execute_workflow(self, workflow_id: str,
                               task_generator: Any) -> dict[str, Any]:
        """Execute a workflow asynchronously.

        Args:
            workflow_id: The workflow to execute.
            task_generator: An async callable that takes a WorkflowNode and
                           returns a Task. This bridges the engine to the dispatcher.

        Returns:
            Execution results summary.
        """
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow {workflow_id} not found")

        workflow.status = WorkflowStatus.RUNNING
        workflow.started_at = datetime.utcnow()
        self._node_status = {}
        self._notify("workflow_started", {"workflow_id": workflow_id})

        sorted_nodes = self._topological_sort(workflow)
        results = {}

        try:
            for node in sorted_nodes:
                # Check if node is ready
                upstream = workflow.get_upstream_nodes(node.id)
                should_skip = False
                for u_node in upstream:
                    u_status = self._node_status.get(u_node.id, {})
                    if u_status.get("status") == "failed":
                        # Check edge condition
                        edge = next(
                            (e for e in workflow.edges
                             if e.source_id == u_node.id and e.target_id == node.id),
                            None,
                        )
                        if edge and edge.condition == "on_failure":
                            continue
                        should_skip = True
                        break
                    if u_status.get("status") == "skipped" and node.node_type != "condition":
                        should_skip = True
                        break

                if should_skip:
                    self._node_status[node.id] = {
                        "status": "skipped",
                        "reason": "upstream node failed or skipped",
                    }
                    continue

                # Update node status
                self._node_status[node.id] = {
                    "status": "running",
                    "started_at": datetime.utcnow(),
                }
                self._notify("node_started", {
                    "workflow_id": workflow_id,
                    "node_id": node.id,
                    "node_label": node.label,
                })

                # Pass accumulated upstream results into this node's input data.
                # This traverses through ALL upstream nodes (not just direct parents)
                # to ensure the original data list reaches all downstream nodes.
                original_data_list = None
                upstream_metadata = {}
                for completed_id, completed_result in results.items():
                    if isinstance(completed_result, list):
                        original_data_list = completed_result
                    elif isinstance(completed_result, dict):
                        upstream_metadata[completed_id] = completed_result
                    else:
                        upstream_metadata[completed_id] = completed_result

                node.task_config["upstream_metadata"] = upstream_metadata
                if original_data_list is not None:
                    node.task_config["data"] = original_data_list

                # Execute the node
                try:
                    task = await task_generator(node)
                    if task:
                        self._tasks[task.id] = task

                        # Wait for task completion
                        while task.status in (TaskStatus.PENDING, TaskStatus.RUNNING,
                                              TaskStatus.PENDING_REVIEW):
                            await asyncio.sleep(0.5)

                        if task.status == TaskStatus.COMPLETED or task.status == TaskStatus.REVIEWED:
                            self._node_status[node.id] = {
                                "status": "completed",
                                "completed_at": datetime.utcnow(),
                                "task_id": task.id,
                                "result": task.result,
                            }
                            results[node.id] = task.result.data
                            self._notify("node_completed", {
                                "workflow_id": workflow_id,
                                "node_id": node.id,
                                "task_id": task.id,
                            })
                        else:
                            raise Exception(task.result.error or "Task failed")

                except Exception as e:
                    error_msg = str(e)
                    self._node_status[node.id] = {
                        "status": "failed",
                        "error": error_msg,
                    }
                    self._notify("node_failed", {
                        "workflow_id": workflow_id,
                        "node_id": node.id,
                        "error": error_msg,
                    })

                    # Check if workflow should stop
                    should_stop = True
                    downstream = workflow.get_downstream_nodes(node.id)
                    for d_node in downstream:
                        edge = next(
                            (e for e in workflow.edges
                             if e.source_id == node.id and e.target_id == d_node.id),
                            None,
                        )
                        if edge and edge.condition == "on_failure":
                            should_stop = False
                            break

                    if should_stop:
                        workflow.status = WorkflowStatus.FAILED
                        self._notify("workflow_failed", {
                            "workflow_id": workflow_id,
                            "error": error_msg,
                        })
                        return {"status": "failed", "error": error_msg, "results": results}

            workflow.status = WorkflowStatus.COMPLETED
            workflow.completed_at = datetime.utcnow()
            self._notify("workflow_completed", {"workflow_id": workflow_id})
            return {"status": "completed", "results": results}

        except Exception as e:
            workflow.status = WorkflowStatus.FAILED
            workflow.completed_at = datetime.utcnow()
            self._notify("workflow_failed", {
                "workflow_id": workflow_id,
                "error": str(e),
            })
            return {"status": "failed", "error": str(e), "results": results}

    def get_workflow_status(self, workflow_id: str) -> Optional[dict[str, Any]]:
        """Get detailed status of a workflow execution."""
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            return None
        return {
            "workflow_id": workflow_id,
            "name": workflow.name,
            "status": workflow.status,
            "node_statuses": dict(self._node_status),
            "started_at": workflow.started_at,
            "completed_at": workflow.completed_at,
        }

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a task by ID."""
        return self._tasks.get(task_id)

    def update_task(self, task: Task) -> None:
        """Update a task in the engine's task store."""
        self._tasks[task.id] = task


# Global singleton
workflow_engine = WorkflowEngine()
