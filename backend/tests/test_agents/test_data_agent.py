"""Tests for the Data Agent."""

import pytest

from app.agents.data_agent import DataAgent
from app.models.task import Task, TaskStatus


@pytest.fixture
def agent():
    return DataAgent()


@pytest.mark.asyncio
class TestDataAgent:
    async def test_extract_sample_data(self, agent):
        task = Task(
            title="Extract Sample Data",
            agent_role="data_agent",
            input_data={
                "source_type": "sample",
                "sample_rows": 10,
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert result.data is not None
        assert len(result.data) == 10
        assert "date" in result.data[0]
        assert "revenue" in result.data[0]

    async def test_extract_with_custom_columns(self, agent):
        task = Task(
            title="Custom Columns",
            agent_role="data_agent",
            input_data={
                "source_type": "sample",
                "sample_rows": 5,
                "columns": ["date", "value"],
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert len(result.data) == 5

    async def test_unsupported_source_type(self, agent):
        task = Task(
            title="Bad Source",
            agent_role="data_agent",
            input_data={"source_type": "invalid"},
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.FAILED

    async def test_agent_role(self, agent):
        assert agent._get_role() == "data_agent"

    async def test_agent_info(self, agent):
        assert agent.info.role == "data_agent"
        assert "csv_parser" in agent.info.tools

    async def test_extract_large_sample(self, agent):
        task = Task(
            title="Large Sample",
            agent_role="data_agent",
            input_data={
                "source_type": "sample",
                "sample_rows": 100,
            },
        )
        result = await agent.run(task)
        assert result.status == TaskStatus.COMPLETED
        assert len(result.data) == 100

    async def test_extract_with_review_flag(self, agent):
        task = Task(
            title="With Review",
            agent_role="data_agent",
            input_data={
                "source_type": "sample",
                "sample_rows": 5,
                "need_review": True,
            },
        )
        result = await agent.run(task)
        assert result.need_review is True
