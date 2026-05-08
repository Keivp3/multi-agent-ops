"""Agent models."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


class AgentInfo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    role: str
    description: Optional[str] = None
    tools: list[str] = Field(default_factory=list)
    status: AgentStatus = AgentStatus.IDLE
    llm_required: bool = False
    current_task_id: Optional[str] = None
    completed_tasks: int = 0
    failed_tasks: int = 0
    max_concurrent_tasks: int = 3
    active_task_count: int = 0

    registered_at: datetime = Field(default_factory=datetime.utcnow)
    last_heartbeat: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True
