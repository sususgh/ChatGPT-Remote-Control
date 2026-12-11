# Windows Installation Commands (PowerShell)

This installs the current source preview into an isolated project-local Python environment. It is **not yet a signed EXE/MSI installer** and does not require Administrator rights.

## 1. Download and extract

Download the repository ZIP from GitHub, extract it, then open PowerShell in the folder containing `pyproject.toml`.

## 2. Install

Recommended for the remote desktop agent:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install_windows.ps1
~~~

Local-only dependencies:

~~~powershell
.\scripts\install_windows.ps1 -Mode local
~~~

Developer and test dependencies:

~~~powershell
.\scripts\install_windows.ps1 -Mode dev
~~~

The script checks Python 3.11+, creates or reuses `.venv`, bootstraps pip, retries package downloads, installs the selected dependency set, and verifies that the package imports. It stops on a failed step rather than continuing with a partial installation.

## 3. Start after installation

Local mode:

~~~powershell
.\.venv\Scripts\python.exe -m chatgpt_remote_control
~~~

Remote mode requires relay credentials supplied by the relay administrator in the same PowerShell window:

~~~powershell
$env:CHATGPT_RC_RELAY_URL = "wss://YOUR-RELAY-HOST/v1/device/connect"
$env:CHATGPT_RC_DEVICE_TOKEN = "YOUR-DEVICE-SECRET"
$env:CHATGPT_RC_DEVICE_ID = $env:COMPUTERNAME
.\.venv\Scripts\python.exe -m chatgpt_remote_control.remote_agent
~~~

Never paste device secrets into chat, screenshots, issue trackers, or source control.

## 4. Failure recovery

- **Python not found:** install Python 3.11+ and enable the Python launcher/PATH; reopen PowerShell.
- **Virtual environment creation fails:** repair Python and ensure the standard library `venv` and `ensurepip` modules are available.
- **pip timeout/network error:** retry on a stable network. If your network requires a proxy, configure pip's proxy in your own PowerShell environment.
- **Permission denied:** keep the repository under a user-writable folder such as `$HOME\Projects`; do not run as Administrator by default.
- **Broken environment:** close the app, remove only the repository's `.venv` folder, and rerun the installer. Do not delete source files.
- **Remote connection fails:** verify relay URL, device token, TLS certificate, and network access. Successful installation does not prove that the relay is deployed or the device is paired.

## 5. Verify manually

~~~powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe -c "import chatgpt_remote_control; print('OK')"
~~~

The current repository is a developer preview. This process installs source and dependencies; a signed Windows EXE/MSI package and full end-to-end remote pairing still require separate build and testing.
