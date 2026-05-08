"""Tests for the Analysis Agent."""

import pytest

from app.agents.analysis_agent import AnalysisAgent
from app.models.task import Task, TaskStatus


@pytest.fixture
def agent():
    return AnalysisAgent()


@pytest.fixture
def sample_data():
    import random
    from datetime import datetime, timedelta
    rows = []
    base = datetime(2024, 1, 1)
    for i in range(30):
        rows.append({
            "date": (base + timedelta(days=i)).strftime("%Y-%m-%d"),
            "revenue": round(random.uniform(10000, 50000), 2),
            "users": random.randint(500, 5000),
            "orders": random.randint(50, 500),
        })
    return rows


@pytest.mark.asyncio
class TestAnalysisAgent:
    async def test_summary_analysis(self, agent, sample_data):
        task = Task(
            title="Summary Analysis",
            agent_role="analysis_agent",
            input_data={
                "data": sample_data,
                "analysis_type": "summary",
                "metrics": [
                    {"column": "revenue", "aggregation": "sum", "label": "Total Revenue"},
                    {"column": "users", "aggregation": "avg", "label": "Avg Users"},
                ],
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        metrics = result.data["metrics"]
        assert len(metrics) == 2
        assert metrics[0]["label"] == "Total Revenue"
        assert metrics[0]["aggregation"] == "sum"

    async def test_trend_analysis(self, agent, sample_data):
        task = Task(
            title="Trend Analysis",
            agent_role="analysis_agent",
            input_data={
                "data": sample_data,
                "analysis_type": "trend",
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert "trend_direction" in result.data["metrics"][0]

    async def test_empty_data(self, agent):
        task = Task(
            title="Empty Data",
            agent_role="analysis_agent",
            input_data={"data": [], "analysis_type": "summary"},
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.FAILED

    async def test_anomaly_detection(self, agent, sample_data):
        # Add an anomaly
        sample_data[5]["revenue"] = 1000000
        task = Task(
            title="Anomaly Detection",
            agent_role="analysis_agent",
            input_data={
                "data": sample_data,
                "analysis_type": "anomaly",
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert len(result.data["metrics"]) > 0

    async def test_full_analysis(self, agent, sample_data):
        task = Task(
            title="Full Analysis",
            agent_role="analysis_agent",
            input_data={
                "data": sample_data,
                "analysis_type": "full",
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert "summary" in result.data["metrics"]
        assert "trend" in result.data["metrics"]
        assert "anomalies" in result.data["metrics"]

    async def test_agent_role(self, agent):
        assert agent._get_role() == "analysis_agent"

    async def test_agent_requires_llm(self, agent):
        assert agent._requires_llm() is True
