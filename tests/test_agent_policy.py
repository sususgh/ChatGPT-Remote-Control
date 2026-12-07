from fastapi.testclient import TestClient

from chatgpt_remote_control import agent


def test_health_does_not_require_token(monkeypatch) -> None:
    monkeypatch.setattr(agent, "AGENT_TOKEN", "test-token")
    with TestClient(agent.app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["session_active"] is False
    assert response.json()["remote_exposure"] is False


def test_session_start_requires_token(monkeypatch) -> None:
    monkeypatch.setattr(agent, "AGENT_TOKEN", "test-token")
    with TestClient(agent.app) as client:
        response = client.post("/v1/session/start")
    assert response.status_code == 401


def test_session_start_and_stop(monkeypatch) -> None:
    monkeypatch.setattr(agent, "AGENT_TOKEN", "test-token")
    headers = {"Authorization": "Bearer test-token"}
    with TestClient(agent.app) as client:
        started = client.post("/v1/session/start", headers=headers)
        stopped = client.post("/v1/session/stop", headers=headers)
    assert started.json()["active"] is True
    assert stopped.json()["emergency_stopped"] is True


def test_action_rejected_without_active_session(monkeypatch) -> None:
    monkeypatch.setattr(agent, "AGENT_TOKEN", "test-token")
    headers = {"Authorization": "Bearer test-token"}
    with TestClient(agent.app) as client:
        response = client.post(
            "/v1/action",
            headers=headers,
            json={"type": "mouse_move", "x": 1, "y": 1},
        )
    assert response.status_code == 423
