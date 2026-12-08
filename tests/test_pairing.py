from fastapi.testclient import TestClient

from chatgpt_remote_control import pairing, relay


def setup_function():
    pairing._codes.clear()
    pairing._requests.clear()
    pairing._devices.clear()
    pairing._attempts.clear()


def test_pairing_requires_local_approval_and_supports_revocation(monkeypatch):
    monkeypatch.setattr(pairing, "DEVICE_TOKEN", "device-secret")
    monkeypatch.setattr(pairing, "CONTROLLER_TOKEN", "controller-secret")
    device_headers = {"Authorization": "Bearer device-secret"}
    controller_headers = {"Authorization": "Bearer controller-secret"}

    with TestClient(relay.app) as client:
        created = client.post("/v1/pairing/code", headers=device_headers,
                              json={"device_id": "DESKTOP-01", "display_name": "My PC"})
        assert created.status_code == 200
        code = created.json()["code"]
        assert len(code) == 6 and code.isdigit()

        redeemed = client.post("/v1/pairing/redeem", headers=controller_headers,
                               json={"code": code})
        assert redeemed.status_code == 200
        request_id = redeemed.json()["request_id"]
        assert redeemed.json()["status"] == "awaiting_local_approval"

        # A code is single-use.
        again = client.post("/v1/pairing/redeem", headers=controller_headers,
                            json={"code": code})
        assert again.status_code == 400

        pending = client.get("/v1/pairing/pending", headers=device_headers,
                             params={"device_id": "DESKTOP-01"})
        assert pending.status_code == 200
        assert pending.json()["request_id"] == request_id

        decision = client.post("/v1/pairing/decision", headers=device_headers,
                               params={"device_id": "DESKTOP-01"},
                               json={"request_id": request_id, "approve": True})
        assert decision.status_code == 200
        assert decision.json()["status"] == "paired"

        devices = client.get("/v1/paired-devices", headers=controller_headers)
        assert devices.json()["devices"][0]["device_id"] == "DESKTOP-01"

        revoked = client.delete("/v1/devices/DESKTOP-01/revoke", headers=controller_headers)
        assert revoked.status_code == 200
        assert pairing.is_paired("DESKTOP-01") is False


def test_pairing_code_requires_device_auth(monkeypatch):
    monkeypatch.setattr(pairing, "DEVICE_TOKEN", "device-secret")
    with TestClient(relay.app) as client:
        response = client.post("/v1/pairing/code", json={"device_id": "PC"})
    assert response.status_code == 401


def test_remote_actions_require_paired_device(monkeypatch):
    monkeypatch.setattr(relay, "CONTROLLER_TOKEN", "controller-secret")
    with TestClient(relay.app) as client:
        response = client.get("/v1/devices/PC/screenshot",
                              headers={"Authorization": "Bearer controller-secret"})
    assert response.status_code == 404


def test_controller_generated_code_is_redeemed_by_desktop_and_requires_local_approval(monkeypatch):
    monkeypatch.setattr(pairing, "DEVICE_TOKEN", "device-secret")
    monkeypatch.setattr(pairing, "CONTROLLER_TOKEN", "controller-secret")
    device_headers = {"Authorization": "Bearer device-secret"}
    controller_headers = {"Authorization": "Bearer controller-secret"}
    with TestClient(relay.app) as client:
        generated = client.post("/v1/pairing/controller-code", headers=controller_headers)
        assert generated.status_code == 200
        code = generated.json()["code"]
        assert len(code) == 6 and code.isdigit()
        redeemed = client.post("/v1/pairing/redeem-from-desktop",
            params={"device_id": "DESKTOP-CHATGPT"}, headers=device_headers,
            json={"code": code})
        assert redeemed.status_code == 200
        request_id = redeemed.json()["request_id"]
        assert redeemed.json()["status"] == "awaiting_local_approval"
        duplicate = client.post("/v1/pairing/redeem-from-desktop",
            params={"device_id": "DESKTOP-CHATGPT"}, headers=device_headers,
            json={"code": code})
        assert duplicate.status_code == 400
        pending = client.get("/v1/pairing/pending", headers=device_headers,
            params={"device_id": "DESKTOP-CHATGPT"})
        assert pending.json()["request_id"] == request_id
        approved = client.post("/v1/pairing/decision",
            params={"device_id": "DESKTOP-CHATGPT"}, headers=device_headers,
            json={"request_id": request_id, "approve": True})
        assert approved.json()["status"] == "paired"


def test_controller_can_cancel_pending_pairing_request(monkeypatch):
    monkeypatch.setattr(pairing, "DEVICE_TOKEN", "device-secret")
    monkeypatch.setattr(pairing, "CONTROLLER_TOKEN", "controller-secret")
    device_headers = {"Authorization": "Bearer device-secret"}
    controller_headers = {"Authorization": "Bearer controller-secret"}
    with TestClient(relay.app) as client:
        created = client.post("/v1/pairing/code", headers=device_headers,
                              json={"device_id": "DESKTOP-CANCEL", "display_name": "Cancel PC"})
        code = created.json()["code"]
        redeemed = client.post("/v1/pairing/redeem", headers=controller_headers,
                               json={"code": code})
        request_id = redeemed.json()["request_id"]
        cancelled = client.delete(f"/v1/pairing/requests/{request_id}", headers=controller_headers)
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"
        status = client.get(f"/v1/pairing/status/{request_id}", headers=controller_headers)
        assert status.json()["status"] == "cancelled"
        duplicate = client.delete(f"/v1/pairing/requests/{request_id}", headers=controller_headers)
        assert duplicate.status_code == 409


def test_revoke_calls_live_connection_cleanup_handler(monkeypatch):
    monkeypatch.setattr(pairing, "DEVICE_TOKEN", "device-secret")
    monkeypatch.setattr(pairing, "CONTROLLER_TOKEN", "controller-secret")
    called = []

    async def close_device(device_id):
        called.append(device_id)

    monkeypatch.setattr(pairing, "_revoke_handler", close_device)
    controller_headers = {"Authorization": "Bearer controller-secret"}
    pairing._devices["DESKTOP-LIVE"] = {
        "device_id": "DESKTOP-LIVE",
        "display_name": "Live PC",
        "created_at": 1,
        "revoked_at": None,
    }
    with TestClient(relay.app) as client:
        response = client.delete(
            "/v1/devices/DESKTOP-LIVE/revoke",
            headers=controller_headers,
        )
    assert response.status_code == 200
    assert called == ["DESKTOP-LIVE"]
