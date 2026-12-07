"""Authenticated local Windows desktop-control agent (MVP).

The server binds to loopback by default. Do not expose it directly to the
internet. A reviewed TLS gateway/tunnel and a ChatGPT-compatible remote MCP
connector are separate deployment steps.
"""
from __future__ import annotations

import asyncio
import base64
import hmac
import logging
import os
import threading
import time
from contextlib import asynccontextmanager
from io import BytesIO
from typing import Any

from fastapi import FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

AGENT_TOKEN = os.environ.get("CHATGPT_RC_TOKEN", "")
HOST = os.environ.get("CHATGPT_RC_HOST", "127.0.0.1")
PORT = int(os.environ.get("CHATGPT_RC_PORT", "8765"))
MAX_TYPE_LENGTH = 2000
MAX_SCROLL = 10
MAX_SCREEN_FPS = 5

logger = logging.getLogger(__name__)

_state_lock = threading.RLock()
_session_active = False
_emergency_stopped = False


class Action(BaseModel):
    type: str
    x: int | None = Field(default=None, ge=0, le=100000)
    y: int | None = Field(default=None, ge=0, le=100000)
    button: str = Field(default="left", pattern="^(left|right|middle)$")
    clicks: int = Field(default=1, ge=1, le=2)
    key: str | None = None
    text: str | None = Field(default=None, max_length=MAX_TYPE_LENGTH)
    amount: int = Field(default=0, ge=-MAX_SCROLL, le=MAX_SCROLL)


def _require_token(authorization: str | None) -> None:
    if not AGENT_TOKEN:
        raise HTTPException(status_code=503, detail="Agent token is not configured.")
    expected = f"Bearer {AGENT_TOKEN}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token.")


def _require_active() -> None:
    with _state_lock:
        if not _session_active or _emergency_stopped:
            raise HTTPException(status_code=423, detail="Control session is not active.")


def _pyautogui():
    try:
        import pyautogui
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Desktop dependencies missing. Install the 'desktop' optional dependencies.",
        ) from exc
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.03
    return pyautogui


def _capture_jpeg() -> str:
    try:
        import mss
        from PIL import Image

        with mss.mss() as sct:
            monitor = sct.monitors[1]
            shot = sct.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.rgb)
            image.thumbnail((1600, 1000))
            buffer = BytesIO()
            image.save(buffer, format="JPEG", quality=65, optimize=True)
            return base64.b64encode(buffer.getvalue()).decode("ascii")
    except ImportError as exc:
        raise RuntimeError("Install the 'desktop' optional dependencies.") from exc


def _perform(action: Action) -> dict[str, Any]:
    _require_active()
    gui = _pyautogui()
    kind = action.type

    if kind == "mouse_move":
        if action.x is None or action.y is None:
            raise HTTPException(status_code=422, detail="mouse_move requires x and y.")
        gui.moveTo(action.x, action.y, duration=0)
    elif kind == "mouse_click":
        if action.x is not None and action.y is not None:
            gui.click(action.x, action.y, clicks=action.clicks, button=action.button)
        else:
            gui.click(clicks=action.clicks, button=action.button)
    elif kind == "mouse_scroll":
        if action.amount == 0:
            raise HTTPException(status_code=422, detail="scroll amount cannot be zero.")
        gui.scroll(action.amount)
    elif kind == "key_press":
        if not action.key or len(action.key) > 40:
            raise HTTPException(status_code=422, detail="key_press requires a valid key.")
        gui.press(action.key)
    elif kind == "hotkey":
        if not action.key or len(action.key) > 100:
            raise HTTPException(status_code=422, detail="hotkey requires keys separated by '+'.")
        keys = [part.strip() for part in action.key.split("+") if part.strip()]
        if not 1 <= len(keys) <= 4:
            raise HTTPException(status_code=422, detail="hotkey supports 1 to 4 keys.")
        gui.hotkey(*keys)
    elif kind == "type_text":
        if action.text is None:
            raise HTTPException(status_code=422, detail="type_text requires text.")
        gui.write(action.text, interval=0.005)
    elif kind == "emergency_stop":
        stop_session()
    else:
        raise HTTPException(status_code=422, detail="Unsupported action type.")

    return {"ok": True, "action": kind, "timestamp": time.time()}


def start_session() -> dict[str, Any]:
    global _session_active, _emergency_stopped
    with _state_lock:
        _emergency_stopped = False
        _session_active = True
    return {"active": True, "emergency_stopped": False}


def stop_session() -> dict[str, Any]:
    global _session_active, _emergency_stopped
    with _state_lock:
        _session_active = False
        _emergency_stopped = True
    try:
        gui = _pyautogui()
        gui.mouseUp()
        # This MVP emits discrete key presses, never persistent key-down events.
    except Exception as exc:  # noqa: BLE001 - cleanup must not prevent emergency stop
        logger.warning("Could not release the mouse during session stop: %s", exc)
    return {"active": False, "emergency_stopped": True}


@asynccontextmanager
async def lifespan(_: FastAPI):
    if HOST not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError(
            "Unsafe bind address. MVP agent is loopback-only; use a reviewed "
            "authenticated TLS gateway for remote access."
        )
    yield
    stop_session()


app = FastAPI(title="ChatGPT Remote Control Local Agent", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    with _state_lock:
        return {
            "status": "online",
            "session_active": _session_active,
            "emergency_stopped": _emergency_stopped,
            "remote_exposure": False,
        }


@app.post("/v1/session/start")
def session_start(authorization: str | None = Header(default=None)):
    _require_token(authorization)
    return start_session()


@app.post("/v1/session/stop")
def session_stop(authorization: str | None = Header(default=None)):
    _require_token(authorization)
    return stop_session()


@app.get("/v1/screenshot")
def screenshot(authorization: str | None = Header(default=None)):
    _require_token(authorization)
    _require_active()
    try:
        return {"mime_type": "image/jpeg", "image_base64": _capture_jpeg()}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/v1/action")
def action(payload: Action, authorization: str | None = Header(default=None)):
    _require_token(authorization)
    return _perform(payload)


@app.websocket("/v1/live")
async def live_control(websocket: WebSocket):
    # Authenticate in the first message so the secret is not leaked in URL logs.
    await websocket.accept()
    try:
        auth_message = await asyncio.wait_for(websocket.receive_json(), timeout=5)
    except (TimeoutError, WebSocketDisconnect):
        await websocket.close(code=4401)
        return
    token = auth_message.get("token", "") if isinstance(auth_message, dict) else ""
    if not AGENT_TOKEN or not isinstance(token, str) or not hmac.compare_digest(token, AGENT_TOKEN):
        await websocket.close(code=4401)
        return

    with _state_lock:
        active = _session_active and not _emergency_stopped
    if not active:
        await websocket.close(code=4423)
        return

    try:
        while True:
            frame = await asyncio.to_thread(_capture_jpeg)
            await websocket.send_json({
                "type": "frame",
                "mime_type": "image/jpeg",
                "image_base64": frame,
                "timestamp": time.time(),
            })
            try:
                message = await asyncio.wait_for(
                    websocket.receive_json(), timeout=1 / MAX_SCREEN_FPS
                )
            except asyncio.TimeoutError:
                continue
            if not isinstance(message, dict) or message.get("type") != "action":
                await websocket.send_json({"type": "error", "detail": "Expected an action message."})
                continue
            try:
                payload = Action.model_validate(message.get("action", {}))
                result = await asyncio.to_thread(_perform, payload)
                await websocket.send_json({"type": "action_result", "result": result})
            except Exception as exc:  # noqa: BLE001 - report action failures to the remote client
                logger.exception("Live-control action failed")
                await websocket.send_json({"type": "error", "detail": str(exc)[:300]})
    except WebSocketDisconnect:
        return
