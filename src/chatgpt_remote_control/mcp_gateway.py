"""MCP tools that expose the authenticated relay to ChatGPT clients."""
from __future__ import annotations

import contextlib
import hmac
import os
import re

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from mcp.server.fastmcp import FastMCP

RELAY_API_URL = os.environ.get("CHATGPT_RC_RELAY_API_URL", "http://127.0.0.1:8766")
RELAY_CONTROLLER_TOKEN = os.environ.get("CHATGPT_RC_CONTROLLER_TOKEN", "")
MCP_ACCESS_TOKEN = os.environ.get("CHATGPT_RC_MCP_ACCESS_TOKEN", "")

mcp = FastMCP("ChatGPT Remote Control", stateless_http=True)


def _device_path(device_id: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", device_id):
        raise ValueError("Invalid device ID. Use 1-80 letters, numbers, dots, underscores, or hyphens.")
    return f"/v1/devices/{device_id}"


async def _relay_request(method: str, path: str, payload: dict | None = None):
    if not RELAY_CONTROLLER_TOKEN:
        raise RuntimeError("Relay controller credential is not configured.")
    headers = {"Authorization": f"Bearer {RELAY_CONTROLLER_TOKEN}"}
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.request(
            method, f"{RELAY_API_URL.rstrip('/')}{path}",
            headers=headers, json=payload,
        )
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def computer_list_devices() -> dict:
    """List Windows computers currently connected to the authorized relay."""
    return await _relay_request("GET", "/v1/devices")



@mcp.tool()
async def computer_generate_pairing_code() -> dict:
    """Generate a six-digit, five-minute, single-use code to paste into the Windows computer."""
    return await _relay_request("POST", "/v1/pairing/controller-code")


@mcp.tool()
async def computer_pair_device(code: str) -> dict:
    """Pair a Windows computer by redeeming its six-digit, one-time code. The user must approve on Windows."""
    if not re.fullmatch(r"\d{6}", code):
        raise ValueError("Pairing code must contain exactly six digits.")
    return await _relay_request("POST", "/v1/pairing/redeem", {"code": code})


@mcp.tool()
async def computer_pairing_status(request_id: str) -> dict:
    """Check whether the Windows user approved or rejected a pairing request."""
    return await _relay_request("GET", f"/v1/pairing/status/{request_id}")


@mcp.tool()
async def computer_list_paired_devices() -> dict:
    """List devices paired to this ChatGPT Remote Control gateway."""
    return await _relay_request("GET", "/v1/paired-devices")


@mcp.tool()
async def computer_unpair_device(device_id: str) -> dict:
    """Revoke a paired Windows device so it can no longer receive remote-control commands."""
    return await _relay_request("DELETE", _device_path(device_id) + "/revoke")

@mcp.tool()
async def computer_start_session(device_id: str) -> dict:
    """Start an explicitly requested remote-control session on a paired device."""
    return await _relay_request("POST", _device_path(device_id) + "/session/start")


@mcp.tool()
async def computer_get_screenshot(device_id: str) -> dict:
    """Capture the screen of a device with an active control session."""
    return await _relay_request("GET", _device_path(device_id) + "/screenshot")


@mcp.tool()
async def computer_mouse_move(device_id: str, x: int, y: int) -> dict:
    """Move the mouse pointer to desktop coordinates."""
    return await _relay_request("POST", _device_path(device_id) + "/action",
                                {"type": "mouse_move", "x": x, "y": y})


@mcp.tool()
async def computer_mouse_click(device_id: str, x: int | None = None,
                               y: int | None = None, button: str = "left",
                               clicks: int = 1) -> dict:
    """Click the desktop at optional coordinates using left, right, or middle button."""
    return await _relay_request("POST", f"/v1/devices/{device_id}/action",
                                {"type": "mouse_click", "x": x, "y": y,
                                 "button": button, "clicks": clicks})


@mcp.tool()
async def computer_keyboard_press(device_id: str, key: str) -> dict:
    """Press one named keyboard key."""
    return await _relay_request("POST", f"/v1/devices/{device_id}/action",
                                {"type": "key_press", "key": key})


@mcp.tool()
async def computer_keyboard_hotkey(device_id: str, keys: str) -> dict:
    """Press a key combination, for example CTRL+S or ALT+TAB."""
    return await _relay_request("POST", f"/v1/devices/{device_id}/action",
                                {"type": "hotkey", "key": keys})


@mcp.tool()
async def computer_type_text(device_id: str, text: str) -> dict:
    """Type text into the currently focused application."""
    if len(text) > 2000:
        raise ValueError("Text is limited to 2000 characters per call.")
    return await _relay_request("POST", f"/v1/devices/{device_id}/action",
                                {"type": "type_text", "text": text})


@mcp.tool()
async def computer_mouse_scroll(device_id: str, amount: int) -> dict:
    """Scroll the active desktop view; amount must be between -10 and 10."""
    if amount == 0 or abs(amount) > 10:
        raise ValueError("Scroll amount must be between -10 and 10, excluding zero.")
    return await _relay_request("POST", f"/v1/devices/{device_id}/action",
                                {"type": "mouse_scroll", "amount": amount})


@mcp.tool()
async def computer_stop_session(device_id: str) -> dict:
    """Stop remote control on a device and release the mouse button state."""
    return await _relay_request("POST", _device_path(device_id) + "/session/stop")


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="ChatGPT Remote Control MCP Gateway", lifespan=lifespan)


@app.middleware("http")
async def require_mcp_access_token(request: Request, call_next):
    if request.url.path.startswith("/mcp"):
        if not MCP_ACCESS_TOKEN:
            return JSONResponse({"detail": "MCP access token is not configured."}, status_code=503)
        header = request.headers.get("authorization", "")
        supplied = header.removeprefix("Bearer ").strip() if header.startswith("Bearer ") else ""
        if not hmac.compare_digest(supplied, MCP_ACCESS_TOKEN):
            return JSONResponse({"detail": "Unauthorized MCP client."}, status_code=401)
    return await call_next(request)


@app.get("/health")
def health():
    return {
        "status": "online",
        "mcp_path": "/mcp",
        "mcp_access_configured": bool(MCP_ACCESS_TOKEN),
        "relay_controller_configured": bool(RELAY_CONTROLLER_TOKEN),
    }


app.mount("/mcp", mcp.streamable_http_app())


def main() -> None:
    import uvicorn
    uvicorn.run("chatgpt_remote_control.mcp_gateway:app", host="127.0.0.1", port=8767)


if __name__ == "__main__":
    main()
