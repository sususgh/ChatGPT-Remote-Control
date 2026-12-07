# Windows Quickstart (Developer Preview)

This starts the first local agent prototype. It is **not yet remotely reachable by ChatGPT**: the service intentionally binds to loopback only until the authenticated remote gateway and ChatGPT connector are implemented and reviewed.

## Requirements

- Windows 10/11
- Python 3.11 or newer
- A logged-in interactive desktop session

## Install

Open PowerShell in the repository folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[desktop]"
```

Generate a session token and start the agent:

```powershell
$env:CHATGPT_RC_TOKEN = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:CHATGPT_RC_TOKEN
python -m chatgpt_remote_control
```

Copy the printed token locally. Keep it private: do not paste it into chat, commit it, or put it in screenshots.

## First local test

Open a second PowerShell window. Paste the token into the variable below on your own computer:

```powershell
$env:CHATGPT_RC_TOKEN = "PASTE-THE-LOCAL-TOKEN-HERE"
$headers = @{ Authorization = "Bearer $env:CHATGPT_RC_TOKEN" }
Invoke-RestMethod http://127.0.0.1:8765/health
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/v1/session/start -Headers $headers
Invoke-RestMethod -Uri http://127.0.0.1:8765/v1/screenshot -Headers $headers
```

The screenshot endpoint returns base64-encoded JPEG data. To move the mouse to a point:

```powershell
$body = @{ type = "mouse_move"; x = 500; y = 300 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/v1/action -Headers $headers -ContentType "application/json" -Body $body
```

Stop the session immediately:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/v1/session/stop -Headers $headers
```

## Safety notes

- The agent is loopback-only and refuses non-loopback bind addresses.
- A session must be explicitly started before input or screenshots are accepted.
- The PyAutoGUI upper-left failsafe remains enabled.
- Do not use this prototype to control a computer you do not own or have permission to administer.
- Do not expose port 8765 through router port forwarding. Remote access will be implemented through a separate authenticated TLS gateway.
