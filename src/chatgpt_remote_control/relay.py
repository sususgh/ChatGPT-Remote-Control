"""Authenticated remote relay gateway for connected desktop agents."""
from __future__ import annotations

import asyncio
import hmac
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from chatgpt_remote_control import pairing

DEVICE_TOKEN = os.environ.get("CHATGPT_RC_DEVICE_TOKEN", "")
CONTROLLER_TOKEN = os.environ.get("CHATGPT_RC_CONTROLLER_TOKEN", "")
REQUEST_TIMEOUT = float(os.environ.get("CHATGPT_RC_REQUEST_TIMEOUT", "15"))
_devices: dict[str, WebSocket] = {}
_pending: dict[str, asyncio.Future[dict[str, Any]]] = {}
_pending_devices: dict[str, str] = {}
_lock = asyncio.Lock()
logger = logging.getLogger(__name__)

class RemoteAction(BaseModel):
    type: str
    x: int | None = Field(default=None, ge=0, le=100000)
    y: int | None = Field(default=None, ge=0, le=100000)
    button: str = Field(default="left", pattern="^(left|right|middle)$")
    clicks: int = Field(default=1, ge=1, le=2)
    key: str | None = Field(default=None, max_length=100)
    text: str | None = Field(default=None, max_length=2000)
    amount: int = Field(default=0, ge=-10, le=10)

def _check_secret(provided: str | None, expected: str, label: str) -> None:
    if not expected:
        raise HTTPException(status_code=503, detail=f"{label} secret is not configured.")
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="Invalid bearer token.")

def _check_controller(authorization: str | None) -> None:
    token = authorization.removeprefix("Bearer ").strip() if authorization else None
    _check_secret(token, CONTROLLER_TOKEN, "Controller")

async def _request_device(device_id: str, operation: str, payload: dict[str, Any] | None = None):
    async with _lock:
        socket = _devices.get(device_id)
        if socket is None:
            raise HTTPException(status_code=404, detail="Device is not connected.")
        if not pairing.is_paired(device_id):
            raise HTTPException(status_code=403, detail="Device has not been paired or was revoked.")
        request_id = str(uuid.uuid4())
        future = asyncio.get_running_loop().create_future()
        _pending[request_id] = future
        _pending_devices[request_id] = device_id
    try:
        await socket.send_json({"type":"request","request_id":request_id,
            "operation":operation,"payload":payload or {},"issued_at":time.time()})
        return await asyncio.wait_for(future, timeout=REQUEST_TIMEOUT)
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Device request timed out.") from exc
    except (WebSocketDisconnect, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail="Device connection was lost.") from exc
    finally:
        async with _lock:
            _pending.pop(request_id, None)
            _pending_devices.pop(request_id, None)

@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    async with _lock:
        sockets = list(_devices.values())
        _devices.clear()
    for socket in sockets:
        try:
            await socket.close(code=1001)
        except (OSError, RuntimeError, WebSocketDisconnect) as exc:
            logger.debug("Socket already closed during relay shutdown: %s", exc)

app = FastAPI(title="ChatGPT Remote Control Relay", version="0.3.0", lifespan=lifespan)
async def _close_revoked_device(device_id: str) -> None:
    """Close the active socket and resolve in-flight requests after device revocation."""
    async with _lock:
        socket = _devices.pop(device_id, None)
        pending = [future for request_id, future in _pending.items()
                   if _pending_devices.get(request_id) == device_id]
    for future in pending:
        if not future.done():
            future.set_result({"ok": False, "error": "Device pairing has been revoked."})
    if socket is not None:
        try:
            await socket.close(code=4403, reason="Device pairing has been revoked")
        except (OSError, RuntimeError, WebSocketDisconnect) as exc:
            logger.debug("Revoked device socket was already closed: %s", exc)


pairing.set_revoke_handler(_close_revoked_device)
app.include_router(pairing.router)

@app.get("/health")
def health():
    return {"status":"online","connected_devices":len(_devices),
            "secrets_configured":bool(DEVICE_TOKEN and CONTROLLER_TOKEN)}

@app.get("/v1/devices")
async def list_devices(authorization: str | None = Header(default=None)):
    _check_controller(authorization)
    async with _lock:
        return {"devices":[{"device_id":key,"connected":True} for key in _devices if pairing.is_paired(key)]}

@app.get("/v1/devices/{device_id}/screenshot")
async def screenshot(device_id: str, authorization: str | None = Header(default=None)):
    _check_controller(authorization)
    return await _request_device(device_id, "screenshot")

@app.post("/v1/devices/{device_id}/session/start")
async def start_session(device_id: str, authorization: str | None = Header(default=None)):
    _check_controller(authorization)
    return await _request_device(device_id, "session_start")

@app.post("/v1/devices/{device_id}/session/stop")
async def stop_session(device_id: str, authorization: str | None = Header(default=None)):
    _check_controller(authorization)
    return await _request_device(device_id, "session_stop")

@app.post("/v1/devices/{device_id}/action")
async def perform_action(device_id: str, payload: RemoteAction,
                         authorization: str | None = Header(default=None)):
    _check_controller(authorization)
    return await _request_device(device_id, "action", payload.model_dump())

@app.websocket("/v1/device/connect")
async def device_connect(websocket: WebSocket):
    await websocket.accept()
    device_id = ""
    try:
        auth = await asyncio.wait_for(websocket.receive_json(), timeout=8)
        if not isinstance(auth, dict) or auth.get("type") != "authenticate":
            await websocket.close(code=4401); return
        token = auth.get("token", "")
        if not isinstance(token, str) or not DEVICE_TOKEN or not hmac.compare_digest(token, DEVICE_TOKEN):
            await websocket.close(code=4401); return
        requested_id = auth.get("device_id", "")
        if not isinstance(requested_id, str) or not requested_id or len(requested_id) > 80:
            await websocket.close(code=4400); return
        device_id = requested_id
        registered = pairing._devices.get(device_id)
        if registered and registered.get("revoked_at"):
            await websocket.close(code=4403, reason="Device pairing has been revoked")
            return
        async with _lock:
            previous = _devices.get(device_id)
            _devices[device_id] = websocket
        if previous is not None and previous is not websocket:
            try:
                await previous.close(code=4001, reason="Replaced by a newer authenticated connection")
            except (OSError, RuntimeError, WebSocketDisconnect) as exc:
                logger.debug("Previous device socket was already closed: %s", exc)
        await websocket.send_json({"type":"connected","device_id":device_id})
        while True:
            message = await websocket.receive_json()
            if not isinstance(message, dict): continue
            if message.get("type") == "response":
                request_id = message.get("request_id")
                async with _lock:
                    future = _pending.get(request_id) if isinstance(request_id, str) else None
                if future is not None and not future.done():
                    future.set_result(message.get("result", {"ok":False,"error":"Empty response"}))
            elif message.get("type") == "heartbeat":
                await websocket.send_json({"type":"heartbeat_ack","timestamp":time.time()})
    except (TimeoutError, WebSocketDisconnect):
        pass
    finally:
        if device_id:
            async with _lock:
                if _devices.get(device_id) is websocket:
                    _devices.pop(device_id, None)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("chatgpt_remote_control.relay:app", host="127.0.0.1", port=8766)
