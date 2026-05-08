"""Tests for the Alert Agent."""

import pytest

from app.agents.alert_agent import AlertAgent
from app.models.task import Task, TaskStatus


@pytest.fixture
def agent():
    return AlertAgent()


@pytest.mark.asyncio
class TestAlertAgent:
    async def test_no_alerts_when_normal(self, agent):
        task = Task(
            title="Normal Data",
            agent_role="alert_agent",
            input_data={
                "data": {"metrics": [{"column": "revenue", "value": 100}]},
                "thresholds": {"revenue": {"max": 200}},
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data["total_alerts"] == 0

    async def test_alert_on_threshold_exceeded(self, agent):
        task = Task(
            title="Threshold Exceeded",
            agent_role="alert_agent",
            input_data={
                "data": {"metrics": [{"column": "revenue", "value": 300}]},
                "thresholds": {"revenue": {"max": 200}},
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data["total_alerts"] == 1
        assert result.data["alerts"][0]["severity"] == "high"

    async def test_alert_below_threshold(self, agent):
        task = Task(
            title="Below Threshold",
            agent_role="alert_agent",
            input_data={
                "data": {"metrics": [{"column": "revenue", "value": 50}]},
                "thresholds": {"revenue": {"min": 100}},
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data["total_alerts"] == 1

    async def test_wildcard_threshold(self, agent):
        task = Task(
            title="Wildcard Threshold",
            agent_role="alert_agent",
            input_data={
                "data": {"metrics": [
                    {"column": "a", "value": 999},
                    {"column": "b", "value": 888},
                ]},
                "thresholds": {"*": {"max": 100}},
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data["total_alerts"] == 2

    async def test_log_channel(self, agent):
        task = Task(
            title="Log Alert",
            agent_role="alert_agent",
            input_data={
                "data": {"metrics": [{"column": "x", "value": 999}]},
                "thresholds": {"x": {"max": 100}},
                "channels": ["log"],
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data["notifications"]["log"] is not None

    async def test_agent_role(self, agent):
        assert agent._get_role() == "alert_agent"
