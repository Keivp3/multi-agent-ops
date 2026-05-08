"""Report models."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class ReportFormat(str, Enum):
    MARKDOWN = "markdown"
    HTML = "html"
    PDF = "pdf"
    JSON = "json"


class ReportStatus(str, Enum):
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class ReportTemplate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: Optional[str] = None
    template_type: str = "analysis_report"
    content: str = ""
    variables: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Report(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: Optional[str] = None
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None

    format: ReportFormat = ReportFormat.MARKDOWN
    status: ReportStatus = ReportStatus.GENERATING

    content: str = ""
    summary: Optional[str] = None
    charts: list[dict[str, Any]] = Field(default_factory=list)
    data_tables: list[dict[str, Any]] = Field(default_factory=list)

    metrics: dict[str, Any] = Field(default_factory=dict)
    anomalies: list[dict[str, Any]] = Field(default_factory=list)
    quality_score: Optional[float] = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    generated_at: Optional[datetime] = None
    file_path: Optional[str] = None

    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True
