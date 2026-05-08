"""Workflow management API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException

from app.models.workflow import Workflow, WorkflowNode, WorkflowStatus
from app.orchestrator.dispatcher import task_dispatcher
from app.orchestrator.engine import workflow_engine

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


@router.get("")
async def list_workflows():
    """List all workflows."""
    workflows = workflow_engine.list_workflows()
    return {
        "total": len(workflows),
        "workflows": [
            {
                "id": w.id,
                "name": w.name,
                "status": w.status,
                "created_at": w.created_at.isoformat(),
                "node_count": len(w.nodes),
            }
            for w in workflows
        ],
    }


@router.post("")
async def create_workflow(name: str, description: Optional[str] = None,
                           created_by: Optional[str] = None):
    """Create a new workflow."""
    workflow = workflow_engine.create_workflow(name, description, created_by)
    return workflow.model_dump()


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: str):
    """Get workflow details."""
    workflow = workflow_engine.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow.model_dump()


@router.get("/{workflow_id}/status")
async def get_workflow_status(workflow_id: str):
    """Get workflow execution status."""
    status = workflow_engine.get_workflow_status(workflow_id)
    if not status:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return status


@router.post("/{workflow_id}/nodes")
async def add_workflow_node(workflow_id: str, node: WorkflowNode):
    """Add a node to a workflow."""
    workflow = workflow_engine.add_node(workflow_id, node)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return {"node_id": node.id, "workflow": workflow.model_dump()}


@router.post("/{workflow_id}/edges")
async def add_workflow_edge(workflow_id: str, source_id: str,
                             target_id: str, condition: Optional[str] = None):
    """Add an edge between workflow nodes."""
    workflow = workflow_engine.add_edge(workflow_id, source_id, target_id, condition)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return {"workflow": workflow.model_dump()}


@router.post("/{workflow_id}/execute")
async def execute_workflow(workflow_id: str):
    """Execute a workflow."""
    workflow = workflow_engine.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if workflow.status == WorkflowStatus.RUNNING:
        raise HTTPException(status_code=400, detail="Workflow is already running")

    result = await workflow_engine.execute_workflow(
        workflow_id,
        task_dispatcher.dispatch_workflow_node,
    )
    return result


@router.post("/report-pipeline")
async def create_report_pipeline(
    name: str = "Daily Report",
    source_type: str = "sample",
    sample_rows: int = 30,
    metrics: Optional[list[str]] = None,
    report_format: str = "markdown",
    schedule_cron: Optional[str] = None,
    alert_thresholds: Optional[dict] = None,
    need_review: bool = False,
):
    """Create a complete report generation pipeline workflow.

    This creates a DAG: Data -> Quality -> Analysis -> Report -> (Alert if needed)
    """
    metrics = metrics or ["revenue", "users", "orders"]

    workflow = workflow_engine.create_workflow(
        name=name,
        description=f"Automated report pipeline for {name}",
        created_by="api",
    )

    # Node 1: Data Extraction
    data_node = WorkflowNode(
        label="Extract Data",
        agent_role="data_agent",
        task_config={
            "source_type": source_type,
            "sample_rows": sample_rows,
            "need_review": False,
        },
    )
    workflow = workflow_engine.add_node(workflow.id, data_node)

    # Node 2: Quality Check
    quality_node = WorkflowNode(
        label="Quality Check",
        agent_role="quality_agent",
        task_config={
            "check_type": "full",
            "need_review": need_review,
        },
    )
    workflow = workflow_engine.add_node(workflow.id, quality_node)
    workflow_engine.add_edge(workflow.id, data_node.id, quality_node.id)

    # Node 3: Analysis
    analysis_node = WorkflowNode(
        label="Analysis",
        agent_role="analysis_agent",
        task_config={
            "analysis_type": "full",
            "metrics": [{"column": m, "aggregation": "sum", "label": m} for m in metrics],
            "need_review": False,
        },
    )
    workflow = workflow_engine.add_node(workflow.id, analysis_node)
    workflow_engine.add_edge(workflow.id, quality_node.id, analysis_node.id)

    # Node 4: Report Generation
    report_node = WorkflowNode(
        label="Generate Report",
        agent_role="report_agent",
        task_config={
            "title": name,
            "format": report_format,
            "need_review": need_review,
        },
    )
    workflow = workflow_engine.add_node(workflow.id, report_node)
    workflow_engine.add_edge(workflow.id, analysis_node.id, report_node.id)

    # Node 5: Alert (conditional)
    alert_node = WorkflowNode(
        label="Alert Check",
        agent_role="alert_agent",
        task_config={
            "thresholds": alert_thresholds or {},
            "channels": ["log"],
            "need_review": False,
        },
    )
    workflow = workflow_engine.add_node(workflow.id, alert_node)
    workflow_engine.add_edge(workflow.id, analysis_node.id, alert_node.id)

    # Execute the workflow
    result = await workflow_engine.execute_workflow(
        workflow.id,
        task_dispatcher.dispatch_workflow_node,
    )

    return {
        "workflow_id": workflow.id,
        "workflow_name": name,
        "execution_result": result,
    }
