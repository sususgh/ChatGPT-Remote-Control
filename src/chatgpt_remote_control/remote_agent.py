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


def _run_pairing_window() -> None:
    """Show a Windows pairing window with code entry, bind, approve, and cancel actions."""
    import re
    import tkinter as tk
    from tkinter import ttk

    headers = {"Authorization": f"Bearer {DEVICE_TOKEN}"}
    with httpx.Client(base_url=RELAY_API_URL.rstrip("/"), timeout=8.0) as client:
        root = tk.Tk()
        root.title("ChatGPT Remote Control - 设备绑定")
        root.geometry("470x330")
        root.resizable(False, False)
        root.attributes("-topmost", True)

        status = tk.StringVar(value="正在连接配对服务…")
        pc_code = tk.StringVar(value="获取中…")
        request_id: str | None = None

        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="绑定 ChatGPT 设备", font=("Microsoft YaHei UI", 15, "bold")).pack(anchor="w")
        ttk.Label(frame, text="将 ChatGPT 生成的 6 位绑定码粘贴到下方，然后点击“绑定设备”。").pack(anchor="w", pady=(8, 10))
        code_entry = ttk.Entry(frame, font=("Consolas", 16), justify="center")
        code_entry.pack(fill="x", pady=(0, 8))
        code_entry.focus_set()

        actions = ttk.Frame(frame)
        actions.pack(fill="x")
        bind_button = ttk.Button(actions, text="绑定设备")
        bind_button.pack(side="left", expand=True, fill="x", padx=(0, 5))
        cancel_button = ttk.Button(actions, text="取消")
        cancel_button.pack(side="left", expand=True, fill="x", padx=(5, 0))
        approve_button = ttk.Button(actions, text="批准绑定", state="disabled")
        approve_button.pack(side="left", expand=True, fill="x", padx=(5, 0))
        reject_button = ttk.Button(actions, text="拒绝", state="disabled")
        reject_button.pack(side="left", expand=True, fill="x", padx=(5, 0))

        ttk.Separator(frame).pack(fill="x", pady=12)
        ttk.Label(frame, text="本电脑配对码（6 位数字，有效期 5 分钟）：", font=("Microsoft YaHei UI", 10, "bold")).pack(anchor="w")
        ttk.Label(frame, textvariable=pc_code, font=("Consolas", 30, "bold"), foreground="#1769e0").pack(anchor="center", pady=8)

        def copy_pc_code() -> None:
            value = pc_code.get().strip()
            if re.fullmatch(r"\\d{6}", value):
                root.clipboard_clear()
                root.clipboard_append(value)
                set_status("配对码已复制。请在 ChatGPT / DSH 插件中选择“手动输入配对码”。")
            else:
                set_status("当前没有可复制的有效配对码。")

        ttk.Button(frame, text="复制配对码", command=copy_pc_code).pack(anchor="center", pady=(0, 4))
        ttk.Label(frame, textvariable=status, wraplength=420).pack(anchor="w", pady=(8, 0))

        def set_status(message: str) -> None:
            status.set(message)
            root.update_idletasks()

        def create_pc_code() -> None:
            try:
                response = client.post(
                    "/v1/pairing/code",
                    headers=headers,
                    json={"device_id": DEVICE_ID, "display_name": DEVICE_ID},
                )
                if response.status_code == 409:
                    pc_code.set("已绑定")
                    set_status("这台电脑已经绑定。需要移除设备时，请在 ChatGPT 插件中执行取消绑定。")
                    return
                response.raise_for_status()
                result = response.json()
                pc_code.set(str(result.get("code", "生成失败")))
                set_status("电脑配对码已显示。请在 ChatGPT / DSH 插件选择“手动输入配对码”；也可使用插件的扫码功能。")
            except Exception as exc:  # noqa: BLE001 - keep the pairing UI responsive and report request errors
                pc_code.set("不可用")
                set_status(f"配对服务连接失败：{str(exc)[:160]}")

        def decide(approve: bool) -> None:
            nonlocal request_id
            if not request_id:
                return
            try:
                response = client.post(
                    "/v1/pairing/decision",
                    params={"device_id": DEVICE_ID},
                    headers=headers,
                    json={"request_id": request_id, "approve": approve},
                )
                response.raise_for_status()
                result = response.json()
                if result.get("status") == "paired":
                    set_status("绑定成功！这台电脑已获本机批准。")
                else:
                    set_status("已拒绝/取消本次绑定请求。")
                request_id = None
                approve_button.configure(state="disabled")
                reject_button.configure(state="disabled")
                bind_button.configure(state="normal")
                code_entry.configure(state="normal")
                code_entry.delete(0, "end")
            except Exception as exc:  # noqa: BLE001 - keep the pairing UI responsive and report request errors
                set_status(f"处理绑定请求失败：{str(exc)[:160]}")

        def bind_device() -> None:
            nonlocal request_id
            code = code_entry.get().strip()
            if not re.fullmatch(r"\d{6}", code):
                set_status("绑定码必须是 6 位数字。")
                return
            try:
                response = client.post(
                    "/v1/pairing/redeem-from-desktop",
                    params={"device_id": DEVICE_ID},
                    headers=headers,
                    json={"code": code},
                )
                response.raise_for_status()
                result = response.json()
                request_id = result["request_id"]
                bind_button.configure(state="disabled")
                code_entry.configure(state="disabled")
                set_status("请求已提交。请在这台电脑上点击“批准绑定”或“取消”。")
                approve_button.configure(state="normal")
                reject_button.configure(state="normal")
            except Exception as exc:  # noqa: BLE001 - keep the pairing UI responsive and report request errors
                set_status(f"绑定失败：{str(exc)[:160]}")

        bind_button.configure(command=bind_device)
        approve_button.configure(command=lambda: decide(True))
        reject_button.configure(command=lambda: decide(False))

        def poll_pending_request() -> None:
            nonlocal request_id
            if request_id is None:
                try:
                    response = client.get(
                        "/v1/pairing/pending",
                        params={"device_id": DEVICE_ID},
                        headers=headers,
                    )
                    response.raise_for_status()
                    pending = response.json()
                    if pending.get("request_id"):
                        request_id = pending["request_id"]
                        requester = pending.get("display_name") or "ChatGPT"
                        set_status(f"收到来自 {requester} 的绑定请求。请在本机批准或拒绝。")
                        bind_button.configure(state="disabled")
                        code_entry.configure(state="disabled")
                        approve_button.configure(state="normal")
                        reject_button.configure(state="normal")
                except Exception as exc:  # noqa: BLE001 - keep the pairing UI responsive and report request errors
                    set_status(f"检查待处理绑定请求失败：{str(exc)[:140]}")
            root.after(1200, poll_pending_request)

        def cancel() -> None:
            if request_id:
                decide(False)
            else:
                code_entry.configure(state="normal")
                code_entry.delete(0, "end")
                set_status("已取消输入，没有提交绑定请求。")

        cancel_button.configure(command=cancel)

        def close_window() -> None:
            if request_id:
                try:
                    decide(False)
                except Exception:
                    logger.exception("Could not reject pending pairing request while closing window")
            root.destroy()

        root.protocol("WM_DELETE_WINDOW", close_window)
        create_pc_code()
        root.after(1200, poll_pending_request)
        root.mainloop()


async def _pairing_console() -> None:
    """Run the interactive Windows pairing window without blocking the relay loop."""
    try:
        await asyncio.to_thread(_run_pairing_window)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.exception("Could not open the Windows pairing window")
        print(f"[ChatGPT Remote Control] Pairing window unavailable: {str(exc)[:180]}")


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
                        except Exception as exc:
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
