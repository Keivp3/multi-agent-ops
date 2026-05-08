"""Tests for API routes using FastAPI TestClient."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.task import Task
from app.orchestrator.engine import workflow_engine


@pytest.fixture
def client():
    return TestClient(app)


class TestHealthAPI:
    def test_health_check(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_dashboard(self, client):
        response = client.get("/api/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert "total_tasks" in data
        assert "agents" in data


class TestTaskAPI:
    def test_list_tasks(self, client):
        response = client.get("/api/tasks")
        assert response.status_code == 200

    def test_create_task(self, client):
        task = Task(title="API Test Task", agent_role="data_agent")
        response = client.post(
            "/api/tasks",
            json=task.model_dump(),
        )
        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data

    def test_get_nonexistent_task(self, client):
        response = client.get("/api/tasks/nonexistent")
        assert response.status_code == 404

    def test_dispatcher_status(self, client):
        response = client.get("/api/tasks/dispatcher/status")
        assert response.status_code == 200


class TestAgentAPI:
    def test_list_agents(self, client):
        response = client.get("/api/agents")
        assert response.status_code == 200


class TestWorkflowAPI:
    def test_list_workflows(self, client):
        response = client.get("/api/workflows")
        assert response.status_code == 200

    def test_create_workflow(self, client):
        response = client.post(
            "/api/workflows",
            params={"name": "Test Workflow", "description": "A test"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Workflow"

    def test_get_nonexistent_workflow(self, client):
        response = client.get("/api/workflows/nonexistent")
        assert response.status_code == 404


class TestReportAPI:
    def test_list_reports(self, client):
        response = client.get("/api/reports")
        assert response.status_code == 200

    def test_get_nonexistent_report(self, client):
        response = client.get("/api/reports/nonexistent")
        assert response.status_code == 404

    def test_delete_nonexistent_report(self, client):
        response = client.delete("/api/reports/nonexistent")
        assert response.status_code == 404


class TestAlertAPI:
    def test_list_alerts(self, client):
        response = client.get("/api/alerts")
        assert response.status_code == 200

    def test_alert_stats(self, client):
        response = client.get("/api/alerts/stats")
        assert response.status_code == 200

    def test_resolve_nonexistent_alert(self, client):
        response = client.post("/api/alerts/nonexistent/resolve")
        # Non-existent alert returns 200 with error message
        assert response.status_code == 200
