# QR and Manual Pairing Design

Status: **Pairing API exists in preview; dual QR UI and camera handoff remain planned and unverified.**

## Goal

Support both QR scanning and six-digit manual matching in both directions, using one pairing state machine:

- Windows computer -> ChatGPT/DSH: the Windows companion displays a QR code and a six-digit manual code. The plugin can scan the QR through the trusted pairing page or accept the six-digit code.
- ChatGPT/DSH -> Windows computer: the plugin/controller can display its own QR handoff and a six-digit code. The Windows companion can scan the QR with its pairing scanner or accept the six-digit code manually.

The two QR codes are not reusable login credentials. They carry only a versioned pairing handoff and a short-lived, one-time code.

## User flows

### A. Windows displays QR + manual code

1. Windows agent requests a one-time code from the relay using its device credential.
2. Windows displays the six-digit code, expiry countdown, and QR side by side.
3. The QR opens the fixed, allowlisted HTTPS pairing page and carries the protocol version, one-time code, and non-secret nonce.
4. ChatGPT/DSH plugin opens **Scan QR code**. If the host cannot access a camera, it opens the trusted HTTPS scanner page in the browser. The plugin also offers **Enter code manually**.
5. The plugin redeems the code using the existing pairing redemption endpoint.
6. Windows displays the requesting controller and requested permissions. The user must approve locally.
7. The plugin reports success only after the pairing status becomes paired.

### B. Plugin/controller displays QR + manual code

1. The authenticated plugin/controller requests a one-time controller code from the relay.
2. The plugin displays a QR handoff and the same six-digit code in a **Connect a Windows computer** view.
3. The QR payload points only to the fixed, allowlisted HTTPS pairing handoff page and includes the short-lived code, protocol version, and non-secret nonce.
4. Windows companion scans the QR or the user types the six-digit code into the Windows pairing dialog.
5. Windows redeems the code through the desktop redemption endpoint.
6. Windows shows a local confirmation dialog. Pairing is not active until the user explicitly approves.
7. The plugin polls status and displays the final result.

## ChatGPT host behavior and limitation

Do not assume the ChatGPT host UI exposes a generic camera scanner to third-party plugins. The supported fallback is a browser-based HTTPS pairing page opened by the user; it requests camera permission only after a deliberate Scan action and can return the validated handoff to the plugin. Manual code entry must always remain available.

OpenAI's current custom-MCP connection documentation describes adding and managing custom MCP servers through ChatGPT's Plugins experience and states that custom MCP connections are web-only. It does not document a general-purpose in-app QR scanner for third-party plugins. Therefore, a direct "scan inside ChatGPT settings" path is a host-dependent enhancement, not a guaranteed capability. Never instruct users to ignore or replace an unrelated already-logged-in desktop entry.

## Payload contract

Use a fixed schema such as:

    {
      "v": 1,
      "type": "susu-remote-pairing",
      "handoff": "https://PAIRING_HOST/pair",
      "code": "123456",
      "nonce": "non-secret-random-value"
    }

The example values above are illustrative only. The handoff origin must be compiled/configured from an allowlist; never navigate to an arbitrary URL supplied by a QR code. Validate version, origin, code format, nonce, expiry, and one-time use before redemption.

## UI requirements

- Windows pairing dialog: QR image, six-digit code, expiry countdown, refresh/cancel, pending request identity, approve/reject buttons.
- Plugin pairing view: **Scan QR code**, **Enter code manually**, **Show my QR code**, six-digit code display, expiry countdown, pending/paired/error states.
- DSH Desktop/Web use the same protocol client and matching UX.
- ChatGPT integration must use the documented MCP connection flow; do not imply that a QR code can install or configure a ChatGPT plugin by itself.
- Camera permission is requested only after the user taps Scan. Explain why it is needed and provide a clear cancel path.
- If camera access is denied or unavailable, manual code entry remains available.

## Security requirements

- Codes are six digits, short-lived (current preview TTL: 300 seconds), single-use, and rate-limited.
- A successful redemption invalidates the code.
- QR contents must never include device tokens, controller tokens, MCP bearer tokens, refresh tokens, passwords, or reusable credentials.
- Accept pairing and redemption only over HTTPS/WSS.
- Enforce rate limits on the relay, not only in the UI.
- Scanning or entering a code creates only a pending request; local Windows approval is mandatory.
- Show the controller identity and requested permission scopes in the Windows approval prompt.
- Audit outcomes without logging codes, QR payloads, tokens, camera frames, or screen contents.
- Keep revoke, disconnect, pause, and emergency-stop controls available.

## Current implementation boundary

The preview relay already exposes six-digit code creation, redemption in both directions, pending status, local approval/rejection, and cancellation endpoints. Pairing state is in-memory and is not production-ready for multi-worker deployment. QR rendering, QR parsing/scanning, browser camera page, desktop QR UI, plugin QR UI, durable storage, and full ChatGPT/DSH end-to-end verification are not implemented. Do not describe the QR UI as available until the code and tests are merged and verified.
