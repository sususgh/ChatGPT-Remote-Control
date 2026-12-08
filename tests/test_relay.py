from fastapi.testclient import TestClient

from chatgpt_remote_control import relay


def test_relay_health(monkeypatch):
    monkeypatch.setattr(relay, "DEVICE_TOKEN", "device-secret")
    monkeypatch.setattr(relay, "CONTROLLER_TOKEN", "controller-secret")
    with TestClient(relay.app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["secrets_configured"] is True

def test_controller_requires_auth(monkeypatch):
    monkeypatch.setattr(relay, "CONTROLLER_TOKEN", "controller-secret")
    with TestClient(relay.app) as client:
        response = client.get("/v1/devices")
    assert response.status_code == 401

def test_controller_cannot_call_unconnected_device(monkeypatch):
    monkeypatch.setattr(relay, "CONTROLLER_TOKEN", "controller-secret")
    with TestClient(relay.app) as client:
        response = client.get("/v1/devices/not-connected/screenshot",
            headers={"Authorization":"Bearer controller-secret"})
    assert response.status_code == 404
