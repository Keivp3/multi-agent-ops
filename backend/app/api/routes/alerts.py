"""Alert history management API routes."""

from typing import Optional

from fastapi import APIRouter

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

# In-memory alert store
_alert_history: list[dict] = []
_alert_id_counter = 0


def record_alert(alert: dict) -> str:
    """Record an alert in the history store."""
    global _alert_id_counter
    _alert_id_counter += 1
    alert_id = f"alert_{_alert_id_counter}"
    from datetime import datetime
    record = {
        "id": alert_id,
        **alert,
        "created_at": datetime.utcnow().isoformat(),
        "resolved": False,
    }
    _alert_history.append(record)
    return alert_id


@router.get("")
async def list_alerts(severity: Optional[str] = None,
                       resolved: Optional[bool] = None,
                       limit: int = 50, offset: int = 0):
    """List alert history."""
    alerts = list(_alert_history)
    if severity:
        alerts = [a for a in alerts if a.get("severity") == severity]
    if resolved is not None:
        alerts = [a for a in alerts if a.get("resolved") == resolved]
    alerts.reverse()
    paginated = alerts[offset:offset + limit]
    return {
        "total": len(alerts),
        "offset": offset,
        "limit": limit,
        "alerts": paginated,
    }


@router.get("/stats")
async def alert_stats():
    """Get alert statistics."""
    total = len(_alert_history)
    by_severity = {}
    unresolved = 0
    for alert in _alert_history:
        sev = alert.get("severity", "unknown")
        by_severity[sev] = by_severity.get(sev, 0) + 1
        if not alert.get("resolved"):
            unresolved += 1
    return {
        "total": total,
        "unresolved": unresolved,
        "by_severity": by_severity,
    }


@router.post("/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    """Mark an alert as resolved."""
    for alert in _alert_history:
        if alert["id"] == alert_id:
            alert["resolved"] = True
            from datetime import datetime
            alert["resolved_at"] = datetime.utcnow().isoformat()
            return {"id": alert_id, "resolved": True}
    return {"error": "Alert not found"}, 404
