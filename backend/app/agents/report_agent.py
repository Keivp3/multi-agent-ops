"""Report Agent - generates structured reports with text and charts."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from jinja2 import Template

from app.agents.base import BaseAgent
from app.config import settings
from app.models.report import Report, ReportFormat, ReportStatus
from app.models.task import Task, TaskResult, TaskStatus


class ReportAgent(BaseAgent):
    """Agent responsible for report generation with text and visualizations."""

    def _get_role(self) -> str:
        return "report_agent"

    def _get_description(self) -> str:
        return "Generates structured reports with text and charts in HTML/Markdown/PDF formats"

    def _get_tool_names(self) -> list[str]:
        return ["chart_generator", "template_renderer"]

    def _requires_llm(self) -> bool:
        return True

    async def _execute(self, task: Task) -> TaskResult:
        input_data = task.input_data
        raw_data = input_data.get("data", {})
        upstream_metadata = input_data.get("upstream_metadata", {})
        report_format = input_data.get("format", "markdown")
        report_title = input_data.get("title", "Analysis Report")

        # Normalize data: if it's a list (raw records), wrap it with upstream metadata
        if isinstance(raw_data, list):
            data = {"raw_records": raw_data, "row_count": len(raw_data)}
            # Merge upstream metadata into data for narrative generation
            for node_id, meta in upstream_metadata.items():
                if isinstance(meta, dict):
                    for k, v in meta.items():
                        if k not in data:
                            data[k] = v
        else:
            data = raw_data

        try:
            report = Report(
                title=report_title,
                task_id=task.id,
                workflow_id=task.workflow_id,
                format=ReportFormat(report_format),
            )

            # Generate narrative
            narrative = await self._generate_narrative(data)

            # Generate charts if data available
            charts = self._generate_charts(data)

            # Generate report content
            content = self._render_report(report_title, narrative, charts, data)

            # Save report
            report_dir = Path(settings.report_dir)
            report_dir.mkdir(parents=True, exist_ok=True)
            file_ext = {"markdown": "md", "html": "html", "json": "json"}.get(report_format, "md")
            file_name = f"{report.id}.{file_ext}"
            file_path = report_dir / file_name
            file_path.write_text(content, encoding="utf-8")

            report.content = content
            report.status = ReportStatus.COMPLETED
            report.generated_at = datetime.utcnow()
            report.file_path = str(file_path)
            report.summary = self._extract_summary(narrative)

            need_review = input_data.get("need_review", False)
            return TaskResult(
                status=TaskStatus.COMPLETED,
                data=report.model_dump(),
                summary=f"Report '{report_title}' generated successfully",
                need_review=need_review,
            )

        except Exception as e:
            error_msg = f"Report generation failed: {str(e)}"
            return TaskResult(status=TaskStatus.FAILED, error=error_msg)

    async def _generate_narrative(self, data: dict) -> str:
        """Generate narrative text for the report."""
        if not self.llm:
            return self._default_narrative(data)

        try:
            analysis_results = data.get("metrics", data.get("analysis", {}))
            interpretation = data.get("interpretation", "")

            prompt = (
                f"Generate a professional business analysis report narrative based on:\n"
                f"Analysis Data: {json.dumps(analysis_results, default=str)[:3000]}\n"
                f"Interpretation: {interpretation[:1000]}\n\n"
                f"Write 3-5 paragraphs covering: key findings, trends, and recommendations."
            )

            return await self._call_llm(
                prompt,
                system_prompt="You are a business analyst. Write clear, professional report narratives.",
            )
        except Exception as e:
            return self._default_narrative(data) + f"\n\n(LLM narrative unavailable: {e})"

    def _default_narrative(self, data: dict) -> str:
        """Generate a default narrative when LLM is not available."""
        metrics = data.get("metrics", data.get("analysis", {}))
        if isinstance(metrics, list):
            metric_lines = [f"- {m.get('label', m.get('column', 'unknown'))}: {m.get('value', 'N/A')}"
                           for m in metrics[:10]]
            return "## Key Metrics\n" + "\n".join(metric_lines)
        return "## Analysis Summary\nAnalysis completed successfully."

    def _generate_charts(self, data: dict) -> list[dict]:
        """Generate chart configurations for the report."""
        charts = []
        metrics = data.get("metrics", data.get("analysis", {}))

        if isinstance(metrics, list):
            # Bar chart for metrics comparison
            metric_data = [{
                "label": m.get("label", m.get("column", "")),
                "value": m.get("value", 0),
            } for m in metrics if "value" in m]

            if metric_data:
                charts.append({
                    "type": "bar",
                    "title": "Metric Comparison",
                    "data": metric_data[:15],
                })

            # Trend data
            trend_data = [{
                "label": m.get("column", ""),
                "growth": m.get("total_growth_pct", 0),
            } for m in metrics if "total_growth_pct" in m]

            if trend_data:
                charts.append({
                    "type": "line",
                    "title": "Growth Trends",
                    "data": trend_data,
                })

        return charts

    def _render_report(self, title: str, narrative: str,
                        charts: list[dict], data: dict) -> str:
        """Render the report in the appropriate format."""
        template_str = """
# {{ title }}

*Generated on {{ date }}*

---

## Executive Summary

{{ narrative }}

---

## Metrics Overview

{% if charts %}
### Charts

{% for chart in charts %}
**{{ chart.title }}**

![{{ chart.title }}](chart://{{ chart.type }}/{{ chart.title | urlencode }})

{% endfor %}
{% endif %}

---

## Detailed Data

{% if analysis %}
### Analysis Results

```json
{{ analysis }}
```
{% endif %}

---

*Report ID: {{ report_id }}*
"""

        template = Template(template_str)
        analysis_json = json.dumps(
            data.get("metrics", data.get("analysis", {})),
            indent=2, default=str,
        )

        return template.render(
            title=title,
            date=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            narrative=narrative,
            charts=charts,
            analysis=analysis_json[:2000],
            report_id=data.get("report_id", "N/A"),
        )

    def _extract_summary(self, narrative: str) -> str:
        """Extract a brief summary from the narrative."""
        sentences = narrative.replace("\n", " ").split(".")
        meaningful = [s.strip() for s in sentences if len(s.strip()) > 20]
        return meaningful[0][:200] if meaningful else narrative[:200]
