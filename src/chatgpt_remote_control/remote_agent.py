"""Outbound WebSocket client connecting a local agent to the relay."""
from __future__ import annotations
import asyncio, json, os, socket, time
from typing import Any
import websockets
from chatgpt_remote_control import agent

RELAY_URL = os.environ.get("CHATGPT_RC_RELAY_URL", "")
DEVICE_TOKEN = os.environ.get("CHATGPT_RC_DEVICE_TOKEN", "")
DEVICE_ID = os.environ.get("CHATGPT_RC_DEVICE_ID", socket.gethostname())

async def _handle_request(message: dict[str, Any]) -> dict[str, Any]:
    operation = message.get("operation")
    payload = message.get("payload") or {}
    if operation == "screenshot":
        agent._require_active()
        return {"ok":True,"mime_type":"image/jpeg",
                "image_base64":await asyncio.to_thread(agent._capture_jpeg)}
    if operation == "session_start": return agent.start_session()
    if operation == "session_stop": return agent.stop_session()
    if operation == "action":
        action = agent.Action.model_validate(payload)
        return await asyncio.to_thread(agent._perform, action)
    return {"ok":False,"error":"Unsupported remote operation."}

async def run_remote_agent() -> None:
    if not RELAY_URL.startswith("wss://"):
        raise RuntimeError("CHATGPT_RC_RELAY_URL must use wss://.")
    if not DEVICE_TOKEN: raise RuntimeError("CHATGPT_RC_DEVICE_TOKEN is not configured.")
    if not DEVICE_ID or len(DEVICE_ID) > 80: raise RuntimeError("CHATGPT_RC_DEVICE_ID is invalid.")
    delay = 1.0
    while True:
        try:
            async with websockets.connect(RELAY_URL, ping_interval=20, ping_timeout=20,
                                          close_timeout=5, max_size=8*1024*1024) as ws:
                await ws.send(json.dumps({"type":"authenticate","token":DEVICE_TOKEN,
                                          "device_id":DEVICE_ID}))
                response = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
                if response.get("type") != "connected":
                    raise RuntimeError("Relay rejected device authentication.")
                delay = 1.0
                async def heartbeat():
                    while True:
                        await asyncio.sleep(15)
                        await ws.send(json.dumps({"type":"heartbeat","timestamp":time.time()}))
                heartbeat_task = asyncio.create_task(heartbeat())
                try:
                    async for raw in ws:
                        message = json.loads(raw)
                        if not isinstance(message, dict) or message.get("type") != "request": continue
                        request_id = message.get("request_id")
                        try: result = await _handle_request(message)
                        except Exception as exc: result = {"ok":False,"error":str(exc)[:300]}
                        await ws.send(json.dumps({"type":"response","request_id":request_id,
                                                  "result":result}))
                finally:
                    heartbeat_task.cancel()
        except asyncio.CancelledError: raise
        except Exception:
            await asyncio.sleep(delay)
            delay = min(delay*2, 30)

def main() -> None:
    asyncio.run(run_remote_agent())

if __name__ == "__main__": main()
