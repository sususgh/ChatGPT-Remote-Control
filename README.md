# ChatGPT Remote Control

An integrated, security-first real-time computer control system designed to let ChatGPT interact with an explicitly authorized Windows PC.

> **Status: early project scaffold.** This repository currently contains architecture and security documentation. It does not yet provide working remote desktop control. Do not expose an unfinished agent to the public internet.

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

## Planned repository layout

```text
src/chatgpt_remote_control/  Python package
docs/                        Architecture and security docs
tests/                       Automated tests
```

## Development roadmap

- [x] Create the independent private repository.
- [x] Establish project scope, architecture, and security baseline.
- [ ] Build the Windows agent shell and health/status reporting.
- [ ] Add authenticated device pairing and secure session transport.
- [ ] Add screenshot capture and user-visible streaming.
- [ ] Add scoped mouse, keyboard, and window tools.
- [ ] Add the MCP server and ChatGPT connection instructions.
- [ ] Add desktop companion UI, logs, pause, and emergency stop.
- [ ] Add application-specific workflows and packaging.

## Development principles

- Least privilege by default; grant broader permissions only when explicitly enabled.
- No hidden persistence, stealth operation, credential harvesting, or covert monitoring.
- No arbitrary command execution without a scoped policy and explicit authorization.
- No destructive action without confirmation.
- Keep the user informed while the computer is being controlled.
- Treat game anti-cheat and application security boundaries as out of scope for bypass.

## License

No license has been selected yet. Until a license is added, all rights are reserved by the copyright holder.
