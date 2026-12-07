"""Outbound WebSocket client connecting a local agent to the relay."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import socket
import time
from typing import Any

import httpx
import websockets

from chatgpt_remote_control import agent

RELAY_URL = os.environ.get("CHATGPT_RC_RELAY_URL", "")
DEVICE_TOKEN = os.environ.get("CHATGPT_RC_DEVICE_TOKEN", "")
DEVICE_ID = os.environ.get("CHATGPT_RC_DEVICE_ID", socket.gethostname())
RELAY_API_URL = os.environ.get("CHATGPT_RC_RELAY_API_URL", "http://127.0.0.1:8766")
logger = logging.getLogger(__name__)


async def _pairing_console() -> None:
    """Display one-time codes and require visible local approval in the Windows console."""
    headers = {"Authorization": f"Bearer {DEVICE_TOKEN}"}
    pasted_code = await asyncio.to_thread(input, "Paste ChatGPT-generated pairing code (Enter to show PC code): ")
    if pasted_code.strip():
        async with httpx.AsyncClient(base_url=RELAY_API_URL.rstrip("/"), timeout=10.0) as client:
            response = await client.post("/v1/pairing/redeem-from-desktop", params={"device_id": DEVICE_ID}, headers={"Authorization": f"Bearer {DEVICE_TOKEN}"}, json={"code": pasted_code.strip()})
            response.raise_for_status()
            request_id = response.json()["request_id"]
            print("Pairing request submitted; approve it on this PC.")
            while True:
                pending = await client.get("/v1/pairing/pending", params={"device_id": DEVICE_ID}, headers={"Authorization": f"Bearer {DEVICE_TOKEN}"})
                pending.raise_for_status()
                item = pending.json()
                if item.get("request_id") == request_id:
                    answer = await asyncio.to_thread(input, "Approve pairing? Type YES: ")
                    decision = await client.post("/v1/pairing/decision", params={"device_id": DEVICE_ID}, headers={"Authorization": f"Bearer {DEVICE_TOKEN}"}, json={"request_id": request_id, "approve": answer.strip() == "YES"})
                    decision.raise_for_status()
                    print("Pairing result: " + decision.json().get("status", "unknown"))
                    return
                await asyncio.sleep(2)
    async with httpx.AsyncClient(base_url=RELAY_API_URL.rstrip("/"), timeout=10.0) as client:
        while True:
            try:
                response = await client.post("/v1/pairing/code", headers=headers,
                    json={"device_id": DEVICE_ID, "display_name": DEVICE_ID})
                if response.status_code == 409:
                    print("[ChatGPT Remote Control] This computer is already paired.")
                    return
                response.raise_for_status()
                result = response.json()
                expires_at = time.time() + int(result.get("expires_in", 300))
                print("\n[ChatGPT Remote Control] Pairing code (valid for 5 minutes):")
                print(f"    {result['code']}\n")
                while time.time() < expires_at:
                    pending = await client.get("/v1/pairing/pending",
                        params={"device_id": DEVICE_ID}, headers=headers)
                    pending.raise_for_status()
                    item = pending.json()
                    if item.get("request_id"):
                        print(f"[ChatGPT Remote Control] ChatGPT requests to pair: {item.get('display_name', DEVICE_ID)}")
                        answer = await asyncio.to_thread(
                            input, "Approve this pairing on this PC? Type YES to approve, anything else to reject: "
                        )
                        decision = await client.post("/v1/pairing/decision",
                            params={"device_id": DEVICE_ID}, headers=headers,
                            json={"request_id": item["request_id"], "approve": answer.strip() == "YES"})
                        decision.raise_for_status()
                        print(f"[ChatGPT Remote Control] Pairing result: {decision.json().get('status')}")
                        if decision.json().get("status") == "paired":
                            return
                        break
                    await asyncio.sleep(2)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - keep the pairing console available on transient failures
                logger.warning("Pairing service unavailable: %s", exc)
                print(f"[ChatGPT Remote Control] Pairing service unavailable: {str(exc)[:180]}")
                await asyncio.sleep(5)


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
    pairing_task = asyncio.create_task(_pairing_console())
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
                        try:
                            result = await _handle_request(message)
                        except Exception as exc:  # noqa: BLE001 - return every operation failure to the controller
                            logger.exception("Remote operation failed")
                            result = {"ok":False,"error":str(exc)[:300]}
                        await ws.send(json.dumps({"type":"response","request_id":request_id,
                                                  "result":result}))
                finally:
                    heartbeat_task.cancel()
        except asyncio.CancelledError:
            pairing_task.cancel()
            raise
        except Exception as exc:  # noqa: BLE001 - reconnect loop must survive transient transport errors
            logger.warning("Relay connection failed; retrying: %s", exc)
            await asyncio.sleep(delay)
            delay = min(delay*2, 30)

def main() -> None:
    asyncio.run(run_remote_agent())

if __name__ == "__main__": main()
