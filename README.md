# ChatGPT Remote Control

An integrated, security-first real-time computer control system designed to let ChatGPT interact with an explicitly authorized Windows PC.

> **Status: developer preview (0.1.0).** The repository now includes a loopback-only Windows agent prototype with authenticated session start/stop, screenshot capture, mouse and keyboard actions, and a basic WebSocket live endpoint. It is not yet a production remote-control service and is not yet connected to ChatGPT.

## Current prototype

- Authenticated local HTTP API.
- Explicit session start and stop.
- Screenshot capture as JPEG.
- Mouse move/click/scroll and keyboard text/key/hotkey actions.
- WebSocket endpoint for repeated screen frames and action messages.
- Loopback-only bind enforced by the agent.
- Local policy engine with fail-closed decisions.
- Emergency stop endpoint.
- PowerShell setup and launcher scripts for Windows.

See [Windows Quickstart](docs/QUICKSTART_WINDOWS.md) before running it.

## Quick start on Windows

From the repository folder, open PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install_windows.ps1
.\scripts\start_agent.ps1
```

The launcher prints a temporary local bearer token. Keep it private. Do not send it in chat or commit it.

## Goals

- Live screen capture and low-latency visual feedback.
- Mouse and keyboard control through a local Windows agent.
- Window, application, and file workflows.
- Assisted workflows for Blender, Unreal Engine, and Bethesda Creation Kit.
- A ChatGPT-compatible MCP tool interface.
- Two-way interaction: the user can take over at any time.
- Auditable actions, clear control indicators, pause, and emergency stop.

## Architecture

The project is one integrated product with separable internal components:

1. **ChatGPT tool gateway** — exposes narrowly scoped tools through a supported MCP connection.
2. **Windows agent** — runs locally, captures the desktop, and performs approved actions.
3. **Secure session channel** — authenticated, encrypted communication initiated by the local agent.
4. **Policy and safety layer** — validates every action against the active session permissions.
5. **Desktop companion UI** — pairing, connection status, permission controls, logs, and emergency stop.

See [Architecture](docs/ARCHITECTURE.md) and [Security](docs/SECURITY.md).

## Permission model

- Observe: screen and window state.
- Interact: mouse, keyboard, and ordinary UI actions.
- Developer: approved project files and development applications.
- Administrator: elevated actions only through a separate Windows consent flow.
- High-risk: destructive, security-sensitive, or external data-transfer actions require per-action confirmation.

A connected ChatGPT session must never silently become unrestricted Windows administrator access. The user must be able to pause or terminate control immediately.

## Repository layout

```text
src/chatgpt_remote_control/  Python agent and policy package
scripts/                     Windows install and launch scripts
docs/                        Architecture, security, and setup docs
tests/                       Automated tests
.github/workflows/           CI test workflow
```

## Development roadmap

- [x] Create the independent private repository.
- [x] Establish project scope, architecture, and security baseline.
- [x] Add the first loopback-only Windows agent prototype.
- [x] Add screenshot and basic mouse/keyboard endpoints.
- [x] Add a first WebSocket frame/action loop.
- [x] Add Windows setup and launch scripts.
- [ ] Run automated tests and Windows smoke tests.
- [ ] Add authenticated device pairing and secure remote session transport.
- [ ] Add a remote MCP gateway and ChatGPT connection instructions.
- [ ] Add desktop companion UI, logs, pause, and emergency stop.
- [ ] Add application-specific workflows and packaging.

## Security warning

The agent intentionally binds to loopback only. Do not expose port 8765 through router port forwarding or bind the prototype to a public/LAN address. Remote access will be added through a separately reviewed authenticated TLS gateway. Keep the bearer token secret.

## Development principles

- Least privilege by default; grant broader permissions only when explicitly enabled.
- No hidden persistence, stealth operation, credential harvesting, or covert monitoring.
- No arbitrary command execution without a scoped policy and explicit authorization.
- No destructive action without confirmation.
- Keep the user informed while the computer is being controlled.
- Treat game anti-cheat and application security boundaries as out of scope for bypass.

## License

No license has been selected yet. Until a license is added, all rights are reserved by the copyright holder.
