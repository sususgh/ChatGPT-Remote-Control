# Security and Permission Model

## Security baseline

The product is designed for powerful assistance without silent or unrestricted access. The local Windows agent is the final enforcement point for every operation.

## Capability levels

| Level | Scope | Default |
| --- | --- | --- |
| Observe | Screen capture and window metadata | Off until session approval |
| Interact | Mouse, keyboard, ordinary UI interaction | Off until granted |
| Developer | Approved project folders and named development apps | Off until granted |
| Administrator | Specific elevated operations through Windows consent | Off |
| High-risk | Destructive changes, security settings, external transfer | Per-action confirmation |

## Mandatory controls

- Explicit device pairing and session approval.
- Visible indicator while remote control is active.
- One-step pause and emergency stop available locally.
- User takeover must immediately suspend automated input.
- Least privilege; never run the whole agent as administrator by default.
- Workspace allowlists for file access.
- Per-action confirmation for deletion, recycle-bin emptying, formatting, partition changes, account/security changes, and outbound transfer of user files.
- Redaction or exclusion of passwords, authentication tokens, private keys, and other secrets from observations and logs.
- Append-only audit events for session start/stop, permission changes, and executed actions.
- Secure credential storage using Windows-provided facilities; never store secrets in source code or plain-text configuration.
- Rate limits, request expiry, replay protection, and strict input validation.
- Safe shutdown that releases all held keys and mouse buttons.

## Prohibited behavior

The agent must not provide stealth control, hidden persistence, covert surveillance, credential theft, security-tool evasion, or bypasses for game anti-cheat and application access controls.

## Threat model to test

1. Stolen or leaked session credential.
2. Compromised ChatGPT gateway requesting unauthorized actions.
3. Malicious content displayed in a browser or document attempting prompt injection.
4. Network interruption during a drag, key hold, or file operation.
5. A user accidentally granting a broader permission than intended.
6. A compromised local process attempting to bypass the policy engine.

## Release gate

Do not publish an internet-accessible control service until pairing, authentication, authorization, transport security, local emergency stop, audit logging, and abuse-case tests have been implemented and reviewed.
