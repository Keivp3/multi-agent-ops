"""Alert Agent - detects anomalies and sends notifications."""

import json
from typing import Any, Optional

import httpx

from app.agents.base import BaseAgent
from app.config import settings
from app.models.task import Task, TaskResult, TaskStatus


class AlertAgent(BaseAgent):
    """Agent responsible for threshold-based alerting and multi-channel notifications."""

    def _get_role(self) -> str:
        return "alert_agent"

    def _get_description(self) -> str:
        return "Detects threshold violations, evaluates alert conditions, and pushes notifications"

    def _get_tool_names(self) -> list[str]:
        return ["rule_engine", "email_notifier", "webhook_notifier"]

    async def _execute(self, task: Task) -> TaskResult:
        input_data = task.input_data
        raw_data = input_data.get("data", {})
        upstream_metadata = input_data.get("upstream_metadata", {})
        thresholds = input_data.get("thresholds", {})
        alert_channels = input_data.get("channels", ["log"])

        # Normalize data: if it's a list (raw records from data agent),
        # look for analysis results in upstream_metadata
        analysis_data = raw_data if not isinstance(raw_data, list) else {"_row_count": len(raw_data)}
        if isinstance(raw_data, list):
            for node_id, meta in upstream_metadata.items():
                if isinstance(meta, dict):
                    for k, v in meta.items():
                        if k not in analysis_data:
                            analysis_data[k] = v

        try:
            alerts = self._evaluate_thresholds(analysis_data, thresholds)
            anomalies = analysis_data.get("anomalies", analysis_data.get("metrics", []))

            if isinstance(anomalies, list):
                for anomaly in anomalies:
                    if anomaly.get("type") == "outlier" or "z_score" in anomaly:
                        alerts.append({
                            "type": "anomaly_detected",
                            "severity": anomaly.get("severity", "medium"),
                            "message": f"Anomaly in {anomaly.get('column', 'unknown')}: "
                                       f"value={anomaly.get('value', 'N/A')}, "
                                       f"expected={anomaly.get('expected', 'N/A')}",
                            "data": anomaly,
                        })

            if not alerts:
                return TaskResult(
                    status=TaskStatus.COMPLETED,
                    data={"alerts": [], "message": "No alerts triggered"},
                    summary="All metrics within normal range",
                )

            # Send notifications
            notification_results = {}
            for channel in alert_channels:
                try:
                    result = await self._send_notification(channel, alerts)
                    notification_results[channel] = result
                except Exception as e:
                    notification_results[channel] = f"Failed: {str(e)}"

            alert_summary = (
                f"Triggered {len(alerts)} alert(s): "
                f"{sum(1 for a in alerts if a.get('severity') == 'high')} high, "
                f"{sum(1 for a in alerts if a.get('severity') == 'medium')} medium severity. "
                f"Notifications sent via: {', '.join(alert_channels)}"
            )

            need_review = any(a.get("severity") == "high" for a in alerts)
            return TaskResult(
                status=TaskStatus.COMPLETED,
                data={
                    "alerts": alerts,
                    "notifications": notification_results,
                    "total_alerts": len(alerts),
                },
                summary=alert_summary,
                need_review=need_review or input_data.get("need_review", False),
            )

        except Exception as e:
            return TaskResult(
                status=TaskStatus.FAILED,
                error=f"Alert processing failed: {str(e)}",
            )

    def _evaluate_thresholds(self, data: Any, thresholds: dict) -> list[dict]:
        """Evaluate data against defined thresholds."""
        alerts = []

        if not thresholds:
            return alerts

        metrics = data
        if isinstance(data, dict):
            metrics = data.get("metrics", data.get("analysis", data))

        if isinstance(metrics, list):
            for metric in metrics:
                column = metric.get("column", metric.get("label", ""))
                value = metric.get("value", metric.get("growth", 0))

                if isinstance(value, (int, float)):
                    col_thresholds = thresholds.get(column, thresholds.get("*", {}))

                    if col_thresholds:
                        max_val = col_thresholds.get("max")
                        min_val = col_thresholds.get("min")
                        change_max = col_thresholds.get("max_change_pct")
                        change_min = col_thresholds.get("min_change_pct")

                        if max_val is not None and value > max_val:
                            alerts.append(self._make_alert(
                                "threshold_exceeded", "high",
                                f"{column} ({value}) exceeds max threshold ({max_val})",
                                {"column": column, "value": value, "threshold": max_val,
                                 "threshold_type": "max"},
                            ))
                        if min_val is not None and value < min_val:
                            alerts.append(self._make_alert(
                                "below_threshold", "high",
                                f"{column} ({value}) below min threshold ({min_val})",
                                {"column": column, "value": value, "threshold": min_val,
                                 "threshold_type": "min"},
                            ))

        return alerts

    def _make_alert(self, alert_type: str, severity: str,
                     message: str, data: dict) -> dict:
        """Create an alert entry."""
        return {
            "type": alert_type,
            "severity": severity,
            "message": message,
            "data": data,
        }

    async def _send_notification(self, channel: str, alerts: list[dict]) -> str:
        """Send notifications through the specified channel."""
        if channel == "log":
            return self._log_alert(alerts)
        elif channel == "wecom":
            return await self._send_wecom(alerts)
        elif channel == "dingtalk":
            return await self._send_dingtalk(alerts)
        elif channel == "email":
            return await self._send_email(alerts)
        return f"Unknown channel: {channel}"

    def _log_alert(self, alerts: list[dict]) -> str:
        """Log alerts to the system log."""
        import logging
        logger = logging.getLogger("alert")
        for alert in alerts:
            logger.warning(f"[{alert['severity'].upper()}] {alert['message']}")
        return f"Logged {len(alerts)} alerts"

    async def _send_wecom(self, alerts: list[dict]) -> str:
        """Send WeCom (WeChat Work) notification."""
        webhook_url = ""  # From config
        if not webhook_url:
            return "WeCom webhook not configured"

        content = "\n".join(f"[{a['severity']}] {a['message']}" for a in alerts)
        payload = {
            "msgtype": "markdown",
            "markdown": {"content": f"## Alert Notification\n{content}"},
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=payload)
            response.raise_for_status()
        return "WeCom notification sent"

    async def _send_dingtalk(self, alerts: list[dict]) -> str:
        """Send DingTalk notification."""
        webhook_url = ""  # From config
        if not webhook_url:
            return "DingTalk webhook not configured"

        content = "\n".join(f"- [{a['severity']}] {a['message']}" for a in alerts)
        payload = {
            "msgtype": "text",
            "text": {"content": f"Alert Notification:\n{content}"},
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=payload)
            response.raise_for_status()
        return "DingTalk notification sent"

    async def _send_email(self, alerts: list[dict]) -> str:
        """Send email notification (placeholder)."""
        # In production, integrate with SMTP
        return "Email notification configured but not implemented"
