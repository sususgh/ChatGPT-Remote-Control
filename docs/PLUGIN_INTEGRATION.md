# ChatGPT Plugin Integration Contract

## Purpose

This document defines how the ChatGPT-facing plugin/connector is intended to work with the Windows agent repository. The plugin and this repository are two halves of one system; they are not two independent remote-control products.

## Current state

- A private ChatGPT plugin named `chatgpt-remote-control` was created and its recorded version is 0.2.0; the repository now exposes preview pairing tools in its MCP gateway.
- This repository contains an initial MCP Streamable HTTP gateway at `/mcp`.
- The plugin's live connection to a deployed instance of this gateway has **not** been confirmed by an end-to-end test.
- The current gateway uses a static bearer token. It is not a full OAuth authorization server.
- The repository now implements preview numeric pairing, local console approval, pairing status, paired-device listing, and revoke APIs. These are not yet production-ready because state is in-memory and the ChatGPT gateway still uses a shared controller bearer token.

Plugin creation, plugin metadata updates, MCP endpoint deployment, and actual Windows control are separate milestones. Do not infer success in one layer from success in another.

## Target topology

```text
ChatGPT plugin / MCP client
          |
          | HTTPS + MCP Streamable HTTP
          v
MCP Gateway (8767 internally)
          |
          | authenticated private HTTP
          v
Relay API (8766 internally)
          |
          | authenticated WSS connection initiated by Windows
          v
Windows Remote Agent
          |
          v
Local Windows desktop
```

## Current MCP tools

The gateway currently registers these tools:

| Tool | Purpose |
|---|---|
| `computer_list_devices` | List currently connected, paired devices |\n| `computer_pair_device` | Redeem a six-digit one-time pairing code |\n| `computer_pairing_status` | Check local approval result |
| `computer_cancel_pairing` | Cancel a pending pairing request before local approval |\n| `computer_list_paired_devices` | List registered paired devices |\n| `computer_unpair_device` | Revoke a paired device |
| `computer_start_session` | Start a device session |
| `computer_get_screenshot` | Capture the desktop |
| `computer_mouse_move` | Move pointer |
| `computer_mouse_click` | Click |
| `computer_mouse_scroll` | Scroll |
| `computer_keyboard_press` | Press one key |
| `computer_keyboard_hotkey` | Send a key combination |
| `computer_type_text` | Type up to 2,000 characters |
| `computer_stop_session` | Stop the session |

These tools are not equivalent to unrestricted access to the whole computer. The code does not currently expose arbitrary shell execution or general file deletion tools.

## Environment variables

| Variable | Component | Meaning |
|---|---|---|
| `CHATGPT_RC_DEVICE_TOKEN` | Relay + Windows agent | Shared device authentication secret in current preview |
| `CHATGPT_RC_CONTROLLER_TOKEN` | Relay + MCP gateway | Relay controller credential |
| `CHATGPT_RC_MCP_ACCESS_TOKEN` | MCP gateway | Protects the public MCP endpoint |
| `CHATGPT_RC_RELAY_API_URL` | MCP gateway | Private relay API base URL |
| `CHATGPT_RC_RELAY_URL` | Windows agent | WSS device endpoint |
| `CHATGPT_RC_DEVICE_ID` | Windows agent | Device identifier |

Use independent high-entropy secrets for each trust boundary. Do not place secrets in source code, GitHub commits, screenshots, issue reports, or ChatGPT messages.

## Required future plugin capabilities

1. Add computer by entering a one-time numeric pairing code.
2. Show pending local approval and pairing outcome.
3. List paired devices and show online/offline/connecting/session states.
4. Cancel a pending pairing request, and separately revoke an already paired device.
4. Select Observe, Standard, Developer, or Full Control permission profile.
5. Start, pause, stop, disconnect, and revoke devices.
6. Display last-seen time and recent safe error status.
7. Require separate confirmation for destructive, administrator, or external-transfer actions.

These are product requirements, not current plugin capabilities unless separately implemented and tested.

## Connection and release checklist

- [ ] Deploy relay behind HTTPS/WSS reverse proxy.
- [ ] Deploy MCP gateway behind HTTPS.
- [ ] Configure independent device, controller, and MCP secrets.
- [ ] Verify `/health` endpoints without exposing secret values.
- [ ] Connect ChatGPT to the correct `/mcp` endpoint using a supported authentication method.
- [ ] Confirm the MCP client can enumerate all expected tools.
- [ ] Start a Windows remote agent and confirm it appears in `computer_list_devices`.
- [ ] Start a session and receive a screenshot.
- [ ] Test one harmless mouse and keyboard action.
- [ ] Stop session and verify input state is released.
- [ ] Test unauthorized token, offline device, timeout, and revoked credentials.
- [ ] Complete pairing-code and local-approval tests before enabling self-service pairing.

## Important product distinction

The private ChatGPT plugin is not the Windows executable and does not itself install or run the Windows agent. The Windows agent must be installed/launched on the user's PC, and the cloud-side Relay/MCP services must be reachable before a remote session can work.
