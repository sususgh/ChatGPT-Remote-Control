# Remote Relay Deployment (Stage 2)

This is an early single-process relay, not a production multi-tenant service.

## Topology

- Windows agent opens an outbound WSS connection.
- Relay authenticates the device with a dedicated device secret.
- Controller calls the relay API with a separate controller secret.
- Relay forwards typed requests and correlates device responses.
- No router port forwarding or inbound Windows connection is required.

## Secrets

Generate two independent random secrets (at least 32 random bytes each):

- CHATGPT_RC_DEVICE_TOKEN: installed only on the Windows agent and relay.
- CHATGPT_RC_CONTROLLER_TOKEN: installed only on the relay and trusted controller.

Never reuse the local-agent token. Never commit secrets or send them in chat.

## Relay server

Run behind a TLS reverse proxy:

~~~bash
python -m pip install -e .
export CHATGPT_RC_DEVICE_TOKEN="replace-with-a-random-device-secret"
export CHATGPT_RC_CONTROLLER_TOKEN="replace-with-a-different-random-controller-secret"
uvicorn chatgpt_remote_control.relay:app --host 127.0.0.1 --port 8766
~~~

The reverse proxy must provide HTTPS/WSS, request-size limits, rate limiting, and redact authorization headers from logs. Keep the ASGI server on loopback or a private interface.

## Windows agent

~~~powershell
$env:CHATGPT_RC_RELAY_URL = "wss://your-relay.example/v1/device/connect"
$env:CHATGPT_RC_DEVICE_TOKEN = "the-device-secret"
$env:CHATGPT_RC_DEVICE_ID = "your-device-id"
python -m chatgpt_remote_control.remote_agent
~~~

The Windows agent initiates the connection. Do not expose its local port to the internet.

## Controller API

Every controller call requires an Authorization: Bearer header containing CHATGPT_RC_CONTROLLER_TOKEN.

- GET /v1/devices — list connected devices.
- POST /v1/devices/{device_id}/session/start — activate a control session.
- GET /v1/devices/{device_id}/screenshot — capture desktop after session activation.
- POST /v1/devices/{device_id}/action — send a typed mouse/keyboard action.
- POST /v1/devices/{device_id}/session/stop — stop control.

## Limitations before production

- Connections and pending requests are in memory; run one process only.
- Controller API is not yet an MCP endpoint.
- Device pairing currently uses provisioned random secrets, not a one-time pairing UI.
- Add a persistent device registry, per-device credentials, revocation, audit log, per-user authorization, quotas, and multi-instance coordination before public service.
- Deploy only behind TLS. Do not use plain ws:// or expose secrets in URLs.
- A visible desktop UI and local takeover controls are still required.
