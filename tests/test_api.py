import pytest
from fastapi.testclient import TestClient
from backend.main import app
import backend.database as database

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test_bizagent.db"))
    with TestClient(app) as test_client:
        yield test_client

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_dashboard_shape(client):
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "invoice_count" in response.json()

def test_agent_returns_response(client):
    response = client.post("/agent/run", json={"agent": "Task Agent", "instruction": "Review today's priorities"})
    assert response.status_code == 200
    assert "response" in response.json()

def test_orchestrator_and_memory(client):
    saved = client.post("/memory", json={"key": "currency", "value": "INR"})
    assert saved.status_code == 200
    assert client.get("/memory").json()[0]["memory_key"] == "currency"
    result = client.post("/agent/orchestrate", json={"instruction": "Review unpaid invoices and task deadlines"})
    assert result.status_code == 200
    assert "Invoice Agent" in result.json()["agents"]

def test_document_analysis(client):
    result = client.post("/documents/analyze", json={
        "document_name": "sample.txt",
        "text": "Invoice No: INV-2026-01\nBill To: Sample Stores\nTotal: 1250.00\nDue Date: 2026-12-30"
    })
    assert result.status_code == 200
    assert result.json()["fields"]["amount"] == 1250.0
    assert result.json()["needs_human_review"] is True

def test_daily_automation_is_idempotent(client):
    first = client.post("/automation/run-daily-check")
    second = client.post("/automation/run-daily-check")
    assert first.status_code == 200 and second.status_code == 200
    assert second.json()["created_count"] == 0

def test_email_requires_approval(client):
    prepared = client.post("/integrations/email/prepare", json={
        "recipient": "demo@example.com", "subject": "Test", "body": "Review only"
    })
    assert prepared.status_code == 200
    approval_id = prepared.json()["approval_id"]
    blocked = client.post(f"/integrations/email/send-approved/{approval_id}")
    assert blocked.status_code == 409
