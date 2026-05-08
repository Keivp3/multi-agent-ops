"""Tests for core infrastructure components."""

import pytest

from app.core.memory import AgentMemory
from app.core.tools import Tool, ToolRegistry
from app.models.task import Task, TaskStatus, TaskPriority


# --- Tool for testing ---
class TestTool(Tool):
    name = "test_tool"
    description = "A test tool"
    parameters = {"type": "object", "properties": {}}

    async def execute(self, **kwargs):
        return {"result": "success"}


# --- Task Model Tests ---

class TestTaskModel:
    def test_task_creation(self):
        task = Task(title="Test Task", agent_role="test_agent")
        assert task.id is not None
        assert task.status == TaskStatus.PENDING
        assert task.priority == TaskPriority.MEDIUM

    def test_task_mark_running(self):
        task = Task(title="Test")
        task.mark_running()
        assert task.status == TaskStatus.RUNNING
        assert task.result.started_at is not None

    def test_task_mark_completed(self):
        task = Task(title="Test")
        task.mark_completed(data={"key": "value"}, summary="Done")
        assert task.status == TaskStatus.COMPLETED
        assert task.result.data == {"key": "value"}
        assert task.result.summary == "Done"

    def test_task_mark_completed_with_review(self):
        task = Task(title="Test")
        task.mark_completed(data={}, need_review=True)
        assert task.status == TaskStatus.PENDING_REVIEW

    def test_task_mark_failed(self):
        task = Task(title="Test")
        task.mark_failed("Something went wrong")
        assert task.status == TaskStatus.FAILED
        assert task.result.error == "Something went wrong"

    def test_task_review_approved(self):
        task = Task(title="Test")
        task.mark_completed(data={}, need_review=True)
        task.review(approved=True, comment="Looks good")
        assert task.status == TaskStatus.REVIEWED
        assert task.result.review_approved is True

    def test_task_review_rejected(self):
        task = Task(title="Test")
        task.mark_completed(data={}, need_review=True)
        task.review(approved=False, comment="Fix this")
        assert task.status == TaskStatus.FAILED
        assert task.result.review_approved is False

    def test_task_with_subtasks(self):
        task = Task(title="Parent")
        task.subtask_ids = ["sub1", "sub2"]
        assert len(task.subtask_ids) == 2

    def test_task_serialization(self):
        task = Task(title="Test")
        dumped = task.model_dump()
        assert dumped["title"] == "Test"
        assert "id" in dumped
        assert "status" in dumped


# --- Agent Memory Tests ---

class TestAgentMemory:
    def test_short_term_memory(self):
        memory = AgentMemory("test_agent")
        memory.add_short_term("query", "test data")
        results = memory.get_short_term()
        assert len(results) == 1
        assert results[0].content == "test data"

    def test_long_term_memory(self):
        memory = AgentMemory("test_agent")
        memory.add_long_term("metric_rule", {"revenue": "sum"})
        result = memory.get_long_term("metric_rule")
        assert result is not None
        assert result.content["revenue"] == "sum"

    def test_short_term_eviction(self):
        memory = AgentMemory("test_agent", max_short_term=3)
        for i in range(5):
            memory.add_short_term(f"key_{i}", f"value_{i}")
        assert len(memory.get_short_term()) == 3
        assert memory.get_short_term()[0].key == "key_2"

    def test_search(self):
        memory = AgentMemory("test_agent")
        memory.add_short_term("error", "connection failed")
        memory.add_short_term("success", "data loaded")
        results = memory.search("error")
        assert len(results) == 1
        assert results[0].key == "error"

    def test_get_recent_context(self):
        memory = AgentMemory("test_agent")
        memory.add_short_term("step1", "started")
        memory.add_short_term("step2", "processing")
        context = memory.get_recent_context()
        assert "step1" in context
        assert "step2" in context

    def test_clear_short_term(self):
        memory = AgentMemory("test_agent")
        memory.add_short_term("key", "value")
        memory.clear_short_term()
        assert len(memory.get_short_term()) == 0


# --- Tool Registry Tests ---

class TestToolRegistry:
    def test_register_and_get(self):
        registry = ToolRegistry()
        tool = TestTool()
        registry.register(tool)
        assert registry.get("test_tool") is tool

    def test_get_all(self):
        registry = ToolRegistry()
        registry.register(TestTool())
        all_tools = registry.get_all()
        assert len(all_tools) == 1

    def test_get_by_names(self):
        registry = ToolRegistry()
        t1 = TestTool()
        t2 = TestTool()
        t2.name = "test_tool_2"
        registry.register(t1)
        registry.register(t2)
        results = registry.get_by_names(["test_tool"])
        assert len(results) == 1

    def test_to_openai_tools(self):
        registry = ToolRegistry()
        registry.register(TestTool())
        openai_tools = registry.to_openai_tools()
        assert len(openai_tools) == 1
        assert openai_tools[0]["type"] == "function"
        assert openai_tools[0]["function"]["name"] == "test_tool"
