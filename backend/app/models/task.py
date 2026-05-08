"""Task models for the multi-agent ops system."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PENDING_REVIEW = "pending_review"
    REVIEWED = "reviewed"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskResult(BaseModel):
    status: TaskStatus = TaskStatus.PENDING
    data: Any = None
    error: Optional[str] = None
    summary: Optional[str] = None
    need_review: bool = False
    review_comment: Optional[str] = None
    review_approved: Optional[bool] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: Optional[str] = None
    task_type: str = "general"
    workflow_id: Optional[str] = None
    agent_role: Optional[str] = None

    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM

    input_data: dict[str, Any] = Field(default_factory=dict)
    result: TaskResult = Field(default_factory=TaskResult)

    parent_task_id: Optional[str] = None
    subtask_ids: list[str] = Field(default_factory=list)
    depends_on: list[str] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    scheduled_at: Optional[datetime] = None

    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def mark_running(self) -> None:
        self.status = TaskStatus.RUNNING
        self.result.started_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_completed(self, data: Any = None, summary: Optional[str] = None,
                       need_review: bool = False) -> None:
        self.status = TaskStatus.PENDING_REVIEW if need_review else TaskStatus.COMPLETED
        self.result.status = self.status
        self.result.data = data
        self.result.summary = summary
        self.result.need_review = need_review
        self.result.completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_failed(self, error: str) -> None:
        self.status = TaskStatus.FAILED
        self.result.status = TaskStatus.FAILED
        self.result.error = error
        self.result.completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def review(self, approved: bool, comment: Optional[str] = None) -> None:
        self.status = TaskStatus.REVIEWED if approved else TaskStatus.FAILED
        self.result.review_approved = approved
        self.result.review_comment = comment
        self.updated_at = datetime.utcnow()

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }
