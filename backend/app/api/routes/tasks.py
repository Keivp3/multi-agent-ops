"""Task management API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException

from app.models.task import Task, TaskPriority, TaskStatus
from app.orchestrator.dispatcher import task_dispatcher
from app.orchestrator.engine import workflow_engine

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("")
async def list_tasks(status: Optional[str] = None,
                      agent_role: Optional[str] = None):
    """List all tasks with optional filters."""
    tasks = list(workflow_engine._tasks.values())

    if status:
        tasks = [t for t in tasks if t.status == status]
    if agent_role:
        tasks = [t for t in tasks if t.agent_role == agent_role]

    return {
        "total": len(tasks),
        "tasks": [t.model_dump() for t in tasks[-50:]],  # Last 50
    }


@router.get("/{task_id}")
async def get_task(task_id: str):
    """Get task details by ID."""
    task = workflow_engine.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task.model_dump()


@router.post("")
async def create_task(task: Task):
    """Create and dispatch a new task."""
    workflow_engine._tasks[task.id] = task
    await task_dispatcher.dispatch(task)
    return {"task_id": task.id, "status": task.status}


@router.post("/{task_id}/review")
async def review_task(task_id: str, approved: bool,
                       comment: Optional[str] = None):
    """Review and approve/reject a task."""
    task = workflow_engine.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != TaskStatus.PENDING_REVIEW:
        raise HTTPException(status_code=400, detail="Task is not pending review")

    task.review(approved, comment)
    return {"task_id": task_id, "status": task.status, "approved": approved}


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str):
    """Cancel a task."""
    task = workflow_engine.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
        raise HTTPException(status_code=400, detail="Task already finished")

    task.status = TaskStatus.CANCELLED
    return {"task_id": task_id, "status": TaskStatus.CANCELLED}


@router.get("/dispatcher/status")
async def dispatcher_status():
    """Get task dispatcher status."""
    return task_dispatcher.get_status()
