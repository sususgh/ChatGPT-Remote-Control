# Windows build and release verification

A Windows GitHub Actions workflow runs on pushes and pull requests to `main`, and can also be started manually from the Actions tab.

It performs:
1. Python 3.11 setup.
2. Installation of desktop, remote, and development dependencies.
3. Python compile check.
4. pytest unit tests.
5. Ruff lint check.
6. PyInstaller builds for the remote and local agents.
7. Inno Setup compilation of a per-user Windows installer.
8. Upload of the build output as a 14-day Actions artifact.

## Downloading a test build

Open the repository's Actions tab, select the latest **Windows build and verification** run, wait for it to complete, then download the `ChatGPT-Remote-Control-Windows` artifact.

## Important configuration requirement

The remote agent requires valid relay configuration before it can connect:
- `CHATGPT_RC_RELAY_URL` (must use `wss://`)
- `CHATGPT_RC_DEVICE_TOKEN`
- optional `CHATGPT_RC_DEVICE_ID`
- `CHATGPT_RC_RELAY_API_URL` (defaults to localhost:8766)

Do not commit device tokens or place them in the installer. Configure secrets only in the user's local environment or an approved secret store.

A green build confirms automated compilation, tests, lint, and installer compilation. It does not replace manual Windows 10/11 installation, launch, pairing, camera, remote-session, upgrade, and uninstall tests. The installer is unsigned until a trusted code-signing certificate is configured.
