$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    throw "Virtual environment not found. Run .\scripts\install_windows.ps1 first."
}

if (-not $env:CHATGPT_RC_RELAY_URL -or -not $env:CHATGPT_RC_DEVICE_TOKEN) {
    throw "Set CHATGPT_RC_RELAY_URL and CHATGPT_RC_DEVICE_TOKEN in this PowerShell session first."
}
if (-not $env:CHATGPT_RC_DEVICE_ID) {
    $env:CHATGPT_RC_DEVICE_ID = $env:COMPUTERNAME
}

Write-Host "Connecting outbound to the configured WSS relay..."
Write-Host "Device ID: $env:CHATGPT_RC_DEVICE_ID"
Write-Host "Press Ctrl+C to disconnect."

& $VenvPython -m chatgpt_remote_control.remote_agent
