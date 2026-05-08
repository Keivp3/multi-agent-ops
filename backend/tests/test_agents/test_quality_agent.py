"""Tests for the Quality Agent."""

import pytest

from app.agents.quality_agent import QualityAgent
from app.models.task import Task, TaskStatus


@pytest.fixture
def agent():
    return QualityAgent()


@pytest.fixture
def clean_data():
    return [
        {"id": 1, "name": "A", "value": 100, "date": "2024-01-01"},
        {"id": 2, "name": "B", "value": 200, "date": "2024-01-02"},
        {"id": 3, "name": "C", "value": 150, "date": "2024-01-03"},
    ]


@pytest.fixture
def dirty_data():
    return [
        {"id": 1, "name": "A", "value": 100, "date": "2024-01-01"},
        {"id": 2, "name": None, "value": None, "date": "invalid-date"},
        {"id": 2, "name": None, "value": 99999, "date": "2024-01-02"},  # duplicate + outlier
        {"id": 4, "name": "D", "value": None, "date": "2024-01-04"},
    ]


@pytest.mark.asyncio
class TestQualityAgent:
    async def test_clean_data_full_check(self, agent, clean_data):
        task = Task(
            title="Quality Check Clean",
            agent_role="quality_agent",
            input_data={"data": clean_data, "check_type": "full"},
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data["quality_score"] >= 90

    async def test_dirty_data_full_check(self, agent, dirty_data):
        task = Task(
            title="Quality Check Dirty",
            agent_role="quality_agent",
            input_data={"data": dirty_data, "check_type": "full"},
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data["quality_score"] < 90
        assert len(result.data["issues"]) > 0

    async def test_null_check(self, agent, dirty_data):
        task = Task(
            title="Null Check",
            agent_role="quality_agent",
            input_data={"data": dirty_data, "check_type": "null"},
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        null_issues = [i for i in result.data["issues"] if i["type"] == "null_value"]
        assert len(null_issues) > 0

    async def test_outlier_check(self, agent, dirty_data):
        task = Task(
            title="Outlier Check",
            agent_role="quality_agent",
            input_data={"data": dirty_data, "check_type": "outlier"},
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED

    async def test_empty_data(self, agent):
        task = Task(
            title="Empty Data",
            agent_role="quality_agent",
            input_data={"data": [], "check_type": "full"},
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.FAILED

    async def test_agent_role(self, agent):
        assert agent._get_role() == "quality_agent"

    async def test_requires_llm(self, agent):
        assert agent._requires_llm() is True
