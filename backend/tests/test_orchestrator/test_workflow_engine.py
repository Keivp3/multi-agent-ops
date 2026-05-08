"""Tests for the DAG workflow engine."""

import pytest

from app.models.workflow import WorkflowNode, NodeType
from app.orchestrator.engine import WorkflowEngine


@pytest.fixture
def engine():
    return WorkflowEngine()


class TestWorkflowEngine:
    def test_create_workflow(self, engine):
        wf = engine.create_workflow("Test Workflow", "A test workflow")
        assert wf.name == "Test Workflow"
        assert wf.description == "A test workflow"
        assert wf.status.value == "created"
        assert wf.id is not None

    def test_add_node(self, engine):
        wf = engine.create_workflow("Test")
        node = WorkflowNode(label="Data Extraction", agent_role="data_agent")
        result = engine.add_node(wf.id, node)
        assert result is not None
        assert len(result.nodes) == 1
        assert result.nodes[0].label == "Data Extraction"

    def test_add_edge(self, engine):
        wf = engine.create_workflow("Test")
        node1 = WorkflowNode(label="Node 1")
        node2 = WorkflowNode(label="Node 2")
        engine.add_node(wf.id, node1)
        engine.add_node(wf.id, node2)
        engine.add_edge(wf.id, node1.id, node2.id)
        assert len(wf.edges) == 1
        assert wf.edges[0].source_id == node1.id
        assert wf.edges[0].target_id == node2.id

    def test_topological_sort_simple(self, engine):
        wf = engine.create_workflow("Test")
        n1 = WorkflowNode(label="A")
        n2 = WorkflowNode(label="B")
        n3 = WorkflowNode(label="C")
        engine.add_node(wf.id, n1)
        engine.add_node(wf.id, n2)
        engine.add_node(wf.id, n3)
        engine.add_edge(wf.id, n1.id, n2.id)
        engine.add_edge(wf.id, n2.id, n3.id)

        sorted_nodes = engine._topological_sort(wf)
        assert [n.id for n in sorted_nodes] == [n1.id, n2.id, n3.id]

    def test_topological_sort_parallel(self, engine):
        wf = engine.create_workflow("Test")
        n1 = WorkflowNode(label="Start")
        n2 = WorkflowNode(label="A")
        n3 = WorkflowNode(label="B")
        n4 = WorkflowNode(label="End")
        engine.add_node(wf.id, n1)
        engine.add_node(wf.id, n2)
        engine.add_node(wf.id, n3)
        engine.add_node(wf.id, n4)
        engine.add_edge(wf.id, n1.id, n2.id)
        engine.add_edge(wf.id, n1.id, n3.id)
        engine.add_edge(wf.id, n2.id, n4.id)
        engine.add_edge(wf.id, n3.id, n4.id)

        sorted_nodes = engine._topological_sort(wf)
        assert sorted_nodes[0].id == n1.id
        assert sorted_nodes[-1].id == n4.id

    def test_get_start_nodes(self, engine):
        wf = engine.create_workflow("Test")
        n1 = WorkflowNode(label="Start")
        n2 = WorkflowNode(label="Next")
        engine.add_node(wf.id, n1)
        engine.add_node(wf.id, n2)
        engine.add_edge(wf.id, n1.id, n2.id)

        start_nodes = wf.get_start_nodes()
        assert len(start_nodes) == 1
        assert start_nodes[0].id == n1.id

    def test_get_downstream_nodes(self, engine):
        wf = engine.create_workflow("Test")
        n1 = WorkflowNode(label="A")
        n2 = WorkflowNode(label="B")
        n3 = WorkflowNode(label="C")
        engine.add_node(wf.id, n1)
        engine.add_node(wf.id, n2)
        engine.add_node(wf.id, n3)
        engine.add_edge(wf.id, n1.id, n2.id)
        engine.add_edge(wf.id, n1.id, n3.id)

        downstream = wf.get_downstream_nodes(n1.id)
        assert len(downstream) == 2

    def test_get_workflow_status(self, engine):
        wf = engine.create_workflow("Test")
        status = engine.get_workflow_status(wf.id)
        assert status is not None
        assert status["name"] == "Test"
        assert status["status"].value == "created"

    def test_get_nonexistent_workflow(self, engine):
        assert engine.get_workflow("nonexistent") is None
        assert engine.get_workflow_status("nonexistent") is None
