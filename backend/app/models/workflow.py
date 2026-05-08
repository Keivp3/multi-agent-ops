"""Workflow models for DAG-based task orchestration."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class WorkflowStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class NodeType(str, Enum):
    TASK = "task"
    CONDITION = "condition"
    PARALLEL = "parallel"
    HUMAN_REVIEW = "human_review"


class WorkflowNode(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    label: str
    node_type: NodeType = NodeType.TASK
    agent_role: Optional[str] = None
    task_config: dict[str, Any] = Field(default_factory=dict)
    need_review: bool = False
    retry_count: int = 0
    max_retries: int = 3
    timeout_seconds: Optional[int] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class WorkflowEdge(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    source_id: str
    target_id: str
    condition: Optional[str] = None  # Expression for conditional branching
    label: Optional[str] = None


class Workflow(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: Optional[str] = None
    status: WorkflowStatus = WorkflowStatus.CREATED

    nodes: list[WorkflowNode] = Field(default_factory=list)
    edges: list[WorkflowEdge] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    created_by: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    def add_node(self, node: WorkflowNode) -> "Workflow":
        self.nodes.append(node)
        self.updated_at = datetime.utcnow()
        return self

    def add_edge(self, source_id: str, target_id: str,
                 condition: Optional[str] = None) -> "Workflow":
        edge = WorkflowEdge(source_id=source_id, target_id=target_id, condition=condition)
        self.edges.append(edge)
        self.updated_at = datetime.utcnow()
        return self

    def get_start_nodes(self) -> list[WorkflowNode]:
        source_ids = {e.source_id for e in self.edges}
        return [n for n in self.nodes if n.id not in source_ids]

    def get_downstream_nodes(self, node_id: str) -> list[WorkflowNode]:
        target_ids = {e.target_id for e in self.edges if e.source_id == node_id}
        return [n for n in self.nodes if n.id in target_ids]

    def get_upstream_nodes(self, node_id: str) -> list[WorkflowNode]:
        source_ids = {e.source_id for e in self.edges if e.target_id == node_id}
        return [n for n in self.nodes if n.id in source_ids]

    class Config:
        use_enum_values = True
