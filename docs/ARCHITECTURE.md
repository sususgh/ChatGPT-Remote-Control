# Architecture

## Product shape

ChatGPT Remote Control is one installable product. Its internal modules may run as separate processes for reliability and isolation, but they are versioned and managed together.

## Components

### 1. ChatGPT tool gateway

A server implementing the supported MCP interface. It exposes typed, narrowly scoped operations rather than a general-purpose unrestricted shell.

Initial tool groups:

- Observation: screenshot, active window, connection status.
- Interaction: mouse movement/click/scroll and keyboard input.
- Desktop: open an approved application, focus or enumerate windows.
- Files: list/read/write within user-approved workspace roots.
- Session: status, pause, resume, stop.

### 2. Windows agent

A local Windows service or user-session process. It is responsible for:

- Capturing the authorized desktop.
- Executing validated input actions.
- Reporting results and health.
- Enforcing local permission policy even if the gateway is compromised.
- Showing a persistent, visible control indicator.

The agent should run as a standard user by default. Elevated work must use a separate, visible Windows consent mechanism.

### 3. Secure session transport

The preferred topology is an outbound connection from the Windows agent to an authenticated gateway. This avoids requiring inbound ports on the user's home router.

Requirements:

- TLS-protected transport.
- Short-lived session credentials and device identity.
- Pairing approval on the Windows device.
- Replay protection and request identifiers.
- Heartbeats, reconnect handling, and safe pause on lost connection.
- No unauthenticated public control endpoint.

### 4. Policy engine

Every action is checked locally against:

- Current session state.
- Granted capability scopes.
- Allowed application and workspace lists.
- Risk classification.
- Confirmation requirements.
- Emergency-stop state.

The gateway may request an action; the local policy engine makes the final authorization decision.

### 5. Desktop companion

A single companion interface manages pairing, connection state, permission scopes, active tasks, logs, pause/resume, and emergency stop.

## Real-time interaction loop

1. The agent captures a frame or relevant UI state.
2. The gateway makes that observation available to ChatGPT.
3. ChatGPT selects a typed action.
4. The gateway forwards the action with session and request identifiers.
5. The local agent validates policy and executes it.
6. The agent returns an outcome and a fresh observation.
7. The loop continues while the session remains authorized.

The implementation should support adaptive frame rate and image quality to balance latency, bandwidth, and privacy.

## Reliability and user takeover

- Local emergency stop must work even when the network is unavailable.
- Physical user input should be able to pause automation or enter takeover mode.
- Disconnects must not leave keys held down or mouse buttons pressed.
- All active input states must be released during shutdown.
- The system must never claim that a remote action succeeded until the agent confirms it.

## Application workflows

Blender, Unreal Engine, and Bethesda Creation Kit workflows should be implemented as optional, application-specific helpers on top of the same safe desktop primitives. Game interaction must respect the game's rules and anti-cheat protections.
