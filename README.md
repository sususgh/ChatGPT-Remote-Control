# ChatGPT Remote Control

A security-first remote desktop agent and MCP gateway for controlling an explicitly authorized Windows PC through ChatGPT.

> **Current status: developer preview — repository version 0.3.0.** The codebase contains a local Windows agent, an authenticated outbound WebSocket relay client, a single-process relay API, and an initial Streamable HTTP MCP gateway. A preview pairing-code flow and MCP device-management tools are now implemented. Persistent storage, per-user OAuth ownership, production hosting, ChatGPT end-to-end connection, and a graphical Windows approval UI have **not** been completed or validated yet.

[简体中文说明](docs/PRODUCT_SPEC.md) · [Windows Quickstart](docs/QUICKSTART_WINDOWS.md) · [Architecture](docs/ARCHITECTURE.md) · [Security](docs/SECURITY.md) · [Relay Deployment](docs/REMOTE_RELAY_DEPLOYMENT.md) · [MCP Gateway](docs/MCP_GATEWAY.md)

## 1. What this project is

This repository is the **Windows/desktop side and its supporting relay/MCP services** for the companion ChatGPT plugin. The plugin and Windows agent are two parts of one product:

1. **Windows agent** — runs on the user's own PC, captures the screen, and performs approved mouse/keyboard actions.
2. **Relay service** — receives the Windows agent's outbound WSS connection and forwards authenticated, typed requests.
3. **MCP gateway** — exposes narrowly scoped computer-control tools over Streamable HTTP.
4. **ChatGPT plugin/connector** — the ChatGPT-facing control surface. It must connect to a deployed, authenticated MCP-compatible endpoint; creating a plugin does not automatically deploy this repository.

The intended flow is:

`ChatGPT → MCP Gateway → Relay → outbound WSS → Windows Agent → local desktop`

The Windows agent must never expose its local control port directly to the public internet.

## 2. Current implementation

| Area | Present in repository | Current limitation |
|---|---|---|
| Local Windows agent | FastAPI agent, loopback bind, bearer token | No packaged desktop UI |
| Screen capture | JPEG screenshot capture | Not yet a production low-latency video stream |
| Mouse/keyboard | Move, click, scroll, key, hotkey, text | Only the implemented typed actions are available |
| Local session | Start/stop and emergency-stop state | No persistent tray UI or physical takeover UI yet |
| Remote transport | Windows-initiated WSS connection, heartbeat, reconnect backoff | Uses provisioned shared device secret |
| Relay | Authenticated device/controller channels and request correlation | Single process; in-memory device/pending-request state |
| MCP gateway | Device list, session, screenshot, mouse, keyboard, text tools | Bearer-token gateway; no OAuth or per-user ownership |
| Pairing | Six-digit one-time code, 5-minute expiry, redemption, status, console approval, in-memory registry | Registry is process-memory only; not production-ready |
| Device management | Paired-device list and revoke API/MCP tools | No durable registry, per-user ownership, or full credential rotation yet |
| Automated checks | pytest test files included | CI and full Windows end-to-end test status is not yet confirmed |

Do not treat a documented roadmap item as an implemented feature. See [Product specification and status](docs/PRODUCT_SPEC.md).

## 3. Windows quick start

Requirements: Windows 10/11, Python 3.11+, PowerShell, and network access to install Python dependencies.

From the repository root:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\run_windows.ps1
```

This creates a project-local `.venv`, installs the desktop dependencies, generates a local token, and starts the loopback-only local agent. Keep the token private. This source-run workflow does not require an MSI/EXE package or administrator privileges, but it **does require Python to be installed separately** and pip to download dependencies.

For remote mode, first deploy the relay and provision the device secret securely. Also set `CHATGPT_RC_RELAY_API_URL` to the relay's HTTPS API base URL on the Windows PC so it can request and poll pairing codes:

```powershell
$env:CHATGPT_RC_RELAY_URL = "wss://YOUR-RELAY-HOST/v1/device/connect"
$env:CHATGPT_RC_DEVICE_TOKEN = "YOUR-DEVICE-SECRET"
$env:CHATGPT_RC_DEVICE_ID = $env:COMPUTERNAME
.\scripts\run_windows.ps1 -Mode remote
```

See [Windows Quickstart](docs/QUICKSTART_WINDOWS.md) and [Remote Relay Deployment](docs/REMOTE_RELAY_DEPLOYMENT.md) for the full procedure.

## 4. Pairing and device-management target

The preview user experience is:

1. Start the Windows app; it displays a short-lived numeric pairing code (planned default: 6 digits, 5-minute expiry).
2. In the ChatGPT plugin, choose **Add computer** and enter the code.
3. The Windows user sees the requesting ChatGPT account/device and explicitly approves the pairing.
4. The service exchanges the one-time code for a high-entropy device credential; the numeric code is never reused as an ongoing authentication secret.
5. The plugin shows the paired PC, connection state, last-seen time, and permission profile.
6. The user can pause, disconnect, revoke, or remove a device.

**Preview limitation:** pairing records live only in relay process memory and disappear on restart. The current remote agent still authenticates its WSS channel with the provisioned `CHATGPT_RC_DEVICE_TOKEN`; pairing does not yet mint a unique per-device credential. Do not expose this preview as a public multi-user service. See [Pairing and device lifecycle](docs/PAIRING_DESIGN.md).

## 5. Permission and safety model

The local Windows agent is the final enforcement point. A remote request is not permission by itself.

- **Observe:** screen capture and basic window information.
- **Standard control:** approved mouse, keyboard, and ordinary UI interaction.
- **Developer control:** approved project folders and development applications.
- **Full control profile:** broad user-authorized desktop interaction, still subject to local policy and per-action safeguards.
- **Administrator operations:** require a separate, visible Windows consent flow; the agent must not run elevated by default.
- **High-risk actions:** deleting files, emptying the Recycle Bin, formatting/partition operations, security/account changes, and external file transfer require separate confirmation.

A local pause/emergency stop and user takeover must always override remote automation. No stealth operation, covert monitoring, credential harvesting, security bypass, or anti-cheat evasion is supported.

## 6. Services and default ports

| Component | Default bind | Purpose |
|---|---|---|
| Local Windows agent | `127.0.0.1:8765` | Local-only control API |
| Relay API | `127.0.0.1:8766` | Authenticated controller API and WSS device endpoint |
| MCP gateway | `127.0.0.1:8767` | Streamable HTTP MCP at `/mcp` |

Only publish the relay and MCP gateway through a properly configured HTTPS/WSS reverse proxy. Keep the Windows agent loopback-only. Do not configure router port forwarding to the Windows agent.

## 7. Development and verification

Install development dependencies:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[desktop,remote,dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check src tests
```

Run these checks before merging. A passing unit test suite does not prove a real ChatGPT-to-Windows remote session works; end-to-end validation requires a deployed relay, TLS, a configured MCP client, and a Windows test machine.

## 8. Roadmap

- [x] Independent repository baseline and Python package.
- [x] Local loopback Windows agent and basic screen/input actions.
- [x] Outbound WSS remote-agent client with heartbeat/reconnect.
- [x] Initial single-process relay and request correlation.
- [x] Initial Streamable HTTP MCP gateway and typed tools.
- [ ] Verify CI, lint, unit tests, and Windows integration tests.
- [x] Implement preview one-time numeric pairing, local console approval, status, device listing, and revoke API/MCP tools.
- [ ] Replace in-memory pairing state with a transactional persistent database and issue unique per-device credentials.
- [ ] Persist device registry, permission grants, audit events, and session history.
- [ ] Add per-user authorization/OAuth and production rate limiting.
- [ ] Add visible Windows companion/tray UI, local takeover, and emergency stop.
- [ ] Add efficient live screen streaming and reconnect/session recovery.
- [ ] Add installer/package signing and update mechanism.
- [ ] Complete real ChatGPT plugin-to-Windows end-to-end acceptance testing.

## 9. Documentation map

- [Product specification and implementation status](docs/PRODUCT_SPEC.md)
- [Pairing and device lifecycle design](docs/PAIRING_DESIGN.md)
- [ChatGPT plugin integration contract](docs/PLUGIN_INTEGRATION.md)
- [Windows Quickstart](docs/QUICKSTART_WINDOWS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security and permissions](docs/SECURITY.md)
- [Remote relay deployment](docs/REMOTE_RELAY_DEPLOYMENT.md)
- [MCP gateway](docs/MCP_GATEWAY.md)

## License

No open-source license has been granted in this repository yet. Until a license file is added, all rights are reserved by the copyright holder. Do not assume that public visibility grants permission to redistribute or relicense the code.
