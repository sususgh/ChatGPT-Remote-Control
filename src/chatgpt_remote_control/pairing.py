"""One-time pairing and device registry for the preview relay.

State is intentionally in-memory in this preview. Use a durable transactional
store before multi-worker or production deployment.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
import uuid
from collections import defaultdict
from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()
DEVICE_TOKEN = os.environ.get("CHATGPT_RC_DEVICE_TOKEN", "")
CONTROLLER_TOKEN = os.environ.get("CHATGPT_RC_CONTROLLER_TOKEN", "")
CODE_TTL = 300
MAX_ATTEMPTS = 5
_LOCKOUT_SECONDS = 300

_codes: dict[str, dict] = {}
_requests: dict[str, dict] = {}
_devices: dict[str, dict] = {}
_attempts: dict[str, list[float]] = defaultdict(list)


def _bearer(value: str | None, expected: str, label: str) -> None:
    token = value.removeprefix("Bearer ").strip() if value else ""
    if not expected:
        raise HTTPException(503, f"{label} credential is not configured.")
    if not token or not hmac.compare_digest(token, expected):
        raise HTTPException(401, "Invalid bearer token.")


def _device_auth(value: str | None) -> None:
    _bearer(value, DEVICE_TOKEN, "Device")


def _controller_auth(value: str | None) -> None:
    _bearer(value, CONTROLLER_TOKEN, "Controller")


def _valid_device_id(value: str) -> str:
    if not value or len(value) > 80 or not all(c.isalnum() or c in "._-" for c in value):
        raise HTTPException(422, "Invalid device_id.")
    return value


def is_paired(device_id: str) -> bool:
    item = _devices.get(device_id)
    return bool(item and not item.get("revoked_at"))


class CodeRequest(BaseModel):
    device_id: str = Field(min_length=1, max_length=80)
    display_name: str = Field(default="", max_length=120)


class RedeemRequest(BaseModel):
    code: str = Field(pattern=r"^\d{6}$")


class DecisionRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=80)
    approve: bool


@router.post("/v1/pairing/code")
def create_pairing_code(body: CodeRequest, authorization: str | None = Header(default=None)):
    _device_auth(authorization)
    device_id = _valid_device_id(body.device_id)
    if is_paired(device_id):
        raise HTTPException(409, "This device is already paired.")
    now = time.time()
    for key in list(_codes):
        if _codes[key]["expires_at"] <= now or _codes[key]["used"]:
            _codes.pop(key, None)
    code = f"{secrets.randbelow(1_000_000):06d}"
    digest = hashlib.sha256(code.encode()).hexdigest()
    _codes[digest] = {
        "device_id": device_id,
        "display_name": body.display_name.strip() or device_id,
        "expires_at": now + CODE_TTL,
        "used": False,
    }
    return {"code": code, "expires_in": CODE_TTL, "device_id": device_id}


@router.post("/v1/pairing/redeem")
def redeem_pairing_code(body: RedeemRequest, request: Request,
                        authorization: str | None = Header(default=None)):
    _controller_auth(authorization)
    now = time.time()
    client = request.client.host if request.client else "unknown"
    recent = [t for t in _attempts[client] if now - t < _LOCKOUT_SECONDS]
    _attempts[client] = recent
    if len(recent) >= MAX_ATTEMPTS:
        raise HTTPException(429, "Too many pairing attempts. Try again later.")
    _attempts[client].append(now)
    digest = hashlib.sha256(body.code.encode()).hexdigest()
    item = _codes.get(digest)
    if not item or item["used"] or item["expires_at"] <= now:
        raise HTTPException(400, "Invalid or expired pairing code.")
    if is_paired(item["device_id"]):
        raise HTTPException(409, "This device is already paired.")
    item["used"] = True
    request_id = str(uuid.uuid4())
    _requests[request_id] = {
        "request_id": request_id,
        "device_id": item["device_id"],
        "display_name": item["display_name"],
        "status": "awaiting_local_approval",
        "created_at": now,
        "expires_at": now + CODE_TTL,
    }
    return {"request_id": request_id, "device_id": item["device_id"],
            "status": "awaiting_local_approval", "expires_in": CODE_TTL}


@router.get("/v1/pairing/pending")
def pending_pairing(device_id: str, authorization: str | None = Header(default=None)):
    _device_auth(authorization)
    device_id = _valid_device_id(device_id)
    now = time.time()
    for item in _requests.values():
        if item["device_id"] == device_id and item["status"] == "awaiting_local_approval":
            if item["expires_at"] <= now:
                item["status"] = "expired"
                continue
            return {k: item[k] for k in ("request_id", "device_id", "display_name", "status", "expires_at")}
    return {"pending": False}


@router.post("/v1/pairing/decision")
def decide_pairing(body: DecisionRequest, device_id: str,
                   authorization: str | None = Header(default=None)):
    _device_auth(authorization)
    device_id = _valid_device_id(device_id)
    item = _requests.get(body.request_id)
    if not item or item["device_id"] != device_id:
        raise HTTPException(404, "Pairing request not found.")
    if item["status"] != "awaiting_local_approval" or item["expires_at"] <= time.time():
        item["status"] = "expired"
        raise HTTPException(410, "Pairing request expired or already handled.")
    if body.approve:
        item["status"] = "paired"
        _devices[device_id] = {
            "device_id": device_id,
            "display_name": item["display_name"],
            "created_at": time.time(),
            "revoked_at": None,
        }
    else:
        item["status"] = "rejected"
    return {"request_id": body.request_id, "status": item["status"]}


@router.get("/v1/pairing/status/{request_id}")
def pairing_status(request_id: str, authorization: str | None = Header(default=None)):
    _controller_auth(authorization)
    item = _requests.get(request_id)
    if not item:
        raise HTTPException(404, "Pairing request not found.")
    if item["status"] == "awaiting_local_approval" and item["expires_at"] <= time.time():
        item["status"] = "expired"
    return {"request_id": request_id, "device_id": item["device_id"], "status": item["status"]}


@router.get("/v1/paired-devices")
def list_paired_devices(authorization: str | None = Header(default=None)):
    _controller_auth(authorization)
    return {"devices": list(_devices.values())}


@router.delete("/v1/devices/{device_id}/revoke")
def revoke_device(device_id: str, authorization: str | None = Header(default=None)):
    _controller_auth(authorization)
    device_id = _valid_device_id(device_id)
    item = _devices.get(device_id)
    if not item or item.get("revoked_at"):
        raise HTTPException(404, "Paired device not found.")
    item["revoked_at"] = time.time()
    item["status"] = "revoked"
    return {"device_id": device_id, "revoked": True}
