from fastapi.testclient import TestClient
from chatgpt_remote_control import mcp_gateway


def test_mcp_health(monkeypatch):
    monkeypatch.setattr(mcp_gateway, "MCP_ACCESS_TOKEN", "mcp-secret")
    monkeypatch.setattr(mcp_gateway, "RELAY_CONTROLLER_TOKEN", "relay-secret")
    with TestClient(mcp_gateway.app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["mcp_access_configured"] is True


def test_mcp_endpoint_requires_access_token(monkeypatch):
    monkeypatch.setattr(mcp_gateway, "MCP_ACCESS_TOKEN", "mcp-secret")
    with TestClient(mcp_gateway.app) as client:
        response = client.post("/mcp", json={})
    assert response.status_code == 401
