# ChatGPT Remote Control

An integrated, security-first real-time computer control system designed to let ChatGPT interact with an explicitly authorized Windows PC.

> **Status: developer preview (0.2.0).** The repository now includes a loopback-only Windows agent, an authenticated outbound WebSocket relay client, a single-process relay API, and an initial Streamable HTTP MCP gateway. End-to-end remote deployment and ChatGPT connection have not yet been validated.

## Current capabilities in code

- Local Windows screenshot capture and mouse/keyboard actions.
- Explicit local control-session start and stop.
- Outbound WSS connection from Windows to a relay (no router port forwarding).
- Separate device, controller, and MCP access secrets.
- Relay request/response correlation for connected devices.
- MCP tools for device listing, session start/stop, screenshot, mouse, and keyboard.
- PowerShell setup and launcher scripts for the local agent.
- Basic authorization and relay tests.

## Project components

1. **Windows agent** — captures the desktop and executes approved local actions.
2. **Remote relay** — maintains authenticated outbound device connections and forwards typed requests.
3. **MCP gateway** — exposes computer-control tools through Streamable HTTP.
4. **Policy layer** — local session checks and permission validation.
5. **Desktop companion UI** — planned pairing, connection status, permission controls, logs, pause, and emergency stop.

## Documentation

- [Windows Quickstart](docs/QUICKSTART_WINDOWS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security](docs/SECURITY.md)
- [Remote Relay Deployment](docs/REMOTE_RELAY_DEPLOYMENT.md)
- [MCP Gateway](docs/MCP_GATEWAY.md)

## Development roadmap

- [x] Independent private repository and project baseline.
- [x] Local Windows agent prototype.
- [x] Local screenshot and basic mouse/keyboard endpoints.
- [x] Authenticated outbound WebSocket remote-agent client.
- [x] Initial single-process relay API.
- [x] Initial Streamable HTTP MCP tools.
- [ ] Run CI and Windows end-to-end tests.
- [ ] Replace provisioned shared secrets with one-time device pairing and revocation.
- [ ] Add persistent relay state, audit log, rate limits, and multi-instance support.
- [ ] Add OAuth or another supported user authorization flow for the hosted MCP endpoint.
- [ ] Add live image streaming optimized for interactive use.
- [ ] Add desktop companion UI, user takeover, and local emergency stop UI.
- [ ] Package and sign the Windows installer.

## Security warning

The relay and MCP gateway are early developer-preview components. Deploy only behind HTTPS/WSS, use independent high-entropy secrets, and keep the relay and MCP controller credentials private. The relay is single-process and stores active connections in memory. Do not expose the local Windows agent port to the internet. Do not use this preview for unattended or high-risk computer operations.

## Permission principles

- Least privilege by default.
- Visible indication while remote control is active.
- User pause and takeover must remain available locally.
- Destructive and external-transfer actions require separate confirmation.
- No stealth operation, credential harvesting, covert monitoring, or security-control bypass.

## License

No license has been selected yet. Until a license is added, all rights are reserved by the copyright holder.
