# QR Code Pairing Design

Status: **Planned — design committed; implementation and end-to-end verification pending.**

## Goal

Allow the Windows companion to display a QR code that the ChatGPT or DSH plugin can scan to initiate the existing one-time device-pairing flow. Both integrations must use the same relay, device identity, approval state machine, and permission model.

## User flow

1. The Windows companion requests a short-lived pairing code from the relay using its device credential.
2. The companion renders a QR code locally. The QR payload contains only the HTTPS pairing-page URL, the six-digit one-time code, a protocol/version marker, and a non-secret request nonce. It must never contain a device token, controller token, MCP bearer token, or reusable credential.
3. The user opens **Scan QR code** in the ChatGPT or DSH plugin. The scanner opens the trusted HTTPS pairing page (or a native scanner where supported) and reads the QR payload.
4. The plugin redeems the code through the existing `POST /v1/pairing/redeem` endpoint. The code is single-use and expires according to the relay's configured TTL (currently 300 seconds).
5. The Windows companion displays the requesting controller and device details. Pairing is not active until the user explicitly approves locally.
6. The plugin polls pairing status and shows success only after the relay reports the approved state. The user then selects explicit permission scopes before starting a remote-control session.

## Scanner compatibility

- **DSH Desktop/Web:** provide a scan action backed by a secure browser camera view when camera APIs are available; retain manual six-digit entry as fallback.
- **ChatGPT integration:** do not assume the host plugin can directly access a camera. Provide an HTTPS pairing page that can request camera permission on a secure origin, then return only the validated one-time pairing result to the integration. Manual code entry remains available.
- Camera permission is requested only after the user taps Scan. Explain why it is needed and provide a clear cancel path.
- If camera access is denied, unavailable, or unsupported, do not block pairing; show manual code entry.

## Security requirements

- QR codes are short-lived and single-use; a successful redemption invalidates the code.
- Enforce rate limits and lockout on the relay, not only in the UI.
- Accept pairing pages and redemption only over HTTPS/WSS.
- Validate the QR protocol version, trusted pairing-page origin, expiry, code format, and nonce before redemption. Never navigate to an arbitrary URL supplied by a QR code.
- QR contents are not authentication credentials. Device/controller secrets must never be embedded in the QR image or URL.
- Local Windows approval remains mandatory. Scanning alone must never authorize screen viewing or input.
- Display the controller identity and requested permission scopes on the Windows approval screen.
- Audit pairing outcomes without logging the code, QR payload, tokens, camera frames, or screen contents.
- Revoke and emergency-stop controls remain available after pairing.

## Implementation tasks

- [ ] Add QR rendering to the Windows pairing window, using a maintained QR library.
- [ ] Add a QR payload builder/parser with strict schema and origin allowlisting.
- [ ] Add a responsive HTTPS scanner page with camera permission UX and manual fallback.
- [ ] Add ChatGPT integration handoff to the scanner page, without assuming direct camera access in the host.
- [ ] Add DSH Desktop and DSH Web scan actions using the same protocol.
- [ ] Add tests for expired, malformed, replayed, wrong-origin, and already-redeemed QR payloads.
- [ ] Add tests proving that scanning without local approval cannot create an authorized device.
- [ ] Run Windows 10/11 and ChatGPT/DSH end-to-end pairing tests.

## Current implementation boundary

The repository already has preview six-digit pairing endpoints and local approval logic, but pairing state is in-memory and the remote agent still uses a provisioned shared device token. QR display, camera scanning, independent per-device credential issuance, durable registry, and end-to-end plugin verification are not implemented by this design document. Do not describe QR pairing as available until the code and tests are merged and verified.
