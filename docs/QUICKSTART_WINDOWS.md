# Windows Quickstart — run from source, no installer package

This project can be launched directly from PowerShell. No MSI/EXE installer, Windows service installer, or administrator permission is required. Python 3.11+ must already be available; the script creates a project-local \`.venv\` and uses pip for Python dependencies.

## 1. Open PowerShell in the cloned/extracted repository

If you downloaded the GitHub ZIP, extract it first, then open PowerShell in the folder containing \`pyproject.toml\`.

## 2. Run the local agent

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\run_windows.ps1
~~~

The script creates \`.venv\`, installs the desktop dependencies from \`pyproject.toml\`, generates a local token, and starts the loopback-only agent. The token stays in this PowerShell window; do not send it in chat or commit it.

## 3. Run the remote agent (after a relay is deployed)

Set the relay URL and device credential in the same PowerShell window. These values must be provisioned by the administrator of your relay; do not paste secrets into ChatGPT:

~~~powershell
$env:CHATGPT_RC_RELAY_URL = "wss://YOUR-RELAY-HOST/v1/device/connect"
$env:CHATGPT_RC_DEVICE_TOKEN = "YOUR-DEVICE-SECRET"
$env:CHATGPT_RC_DEVICE_ID = $env:COMPUTERNAME
.\scripts\run_windows.ps1 -Mode remote
~~~

Remote mode creates the same local virtual environment if needed, installs the desktop and WebSocket dependencies, and starts the outbound WSS client. It does not open an inbound Windows port and does not require router port forwarding.

## Direct commands (without the helper script)

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[desktop,remote]"
$env:CHATGPT_RC_RELAY_URL = "wss://YOUR-RELAY-HOST/v1/device/connect"
$env:CHATGPT_RC_DEVICE_TOKEN = "YOUR-DEVICE-SECRET"
$env:CHATGPT_RC_DEVICE_ID = $env:COMPUTERNAME
.\.venv\Scripts\python.exe -m chatgpt_remote_control.remote_agent
~~~

## Requirements and limitations

- Windows 10/11 and Python 3.11+.
- Python dependencies are downloaded by pip into a local virtual environment; this is not a zero-dependency or fully offline setup.
- If Python is not installed, install it separately. The project script intentionally does not download or silently install an executable installer.
- The remote relay and MCP gateway must be deployed separately before ChatGPT can reach the PC.
- Keep the agent local port bound to loopback. Never configure router port forwarding for port 8765.
