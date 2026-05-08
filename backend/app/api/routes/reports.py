"""Report management API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from app.models.report import Report, ReportFormat, ReportStatus
from app.orchestrator.engine import workflow_engine

router = APIRouter(prefix="/api/reports", tags=["reports"])

# In-memory report store
_reports: dict[str, Report] = {}


@router.get("")
async def list_reports(format: Optional[str] = None,
                        limit: int = 50, offset: int = 0):
    """List all reports."""
    reports = list(_reports.values())
    if format:
        reports = [r for r in reports if r.format == format]
    reports.sort(key=lambda r: r.created_at, reverse=True)
    paginated = reports[offset:offset + limit]
    return {
        "total": len(reports),
        "offset": offset,
        "limit": limit,
        "reports": [r.model_dump() for r in paginated],
    }


@router.get("/{report_id}")
async def get_report(report_id: str):
    """Get report details."""
    report = _reports.get(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report.model_dump()


@router.get("/{report_id}/content")
async def get_report_content(report_id: str):
    """Get report rendered content."""
    report = _reports.get(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    if report.format == ReportFormat.HTML:
        return HTMLResponse(content=report.content)
    return {"content": report.content, "format": report.format}


@router.get("/{report_id}/download")
async def download_report(report_id: str):
    """Download report file."""
    report = _reports.get(report_id)
    if not report or not report.file_path:
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(
        report.file_path,
        filename=f"{report.title}.{report.format}",
        media_type="application/octet-stream",
    )


@router.delete("/{report_id}")
async def delete_report(report_id: str):
    """Delete a report."""
    if report_id not in _reports:
        raise HTTPException(status_code=404, detail="Report not found")
    report = _reports.pop(report_id)
    return {"deleted": report_id}


def store_report(report: Report) -> None:
    """Store a report in the in-memory store."""
    _reports[report.id] = report
