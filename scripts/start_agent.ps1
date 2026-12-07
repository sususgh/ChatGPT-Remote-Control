$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    throw "Virtual environment not found. Run .\scripts\install_windows.ps1 first."
}

$Bytes = New-Object byte[] 32
$Rng = [Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $Rng.GetBytes($Bytes)
}
finally {
    $Rng.Dispose()
}
$env:CHATGPT_RC_TOKEN = [BitConverter]::ToString($Bytes).Replace("-", "")

Write-Host ""
Write-Host "LOCAL AGENT TOKEN (keep private; do not send it to anyone):" -ForegroundColor Yellow
Write-Host $env:CHATGPT_RC_TOKEN -ForegroundColor Yellow
Write-Host ""
Write-Host "Agent is loopback-only at http://127.0.0.1:8765"
Write-Host "Press Ctrl+C to stop the agent."
Write-Host ""

& $VenvPython -m chatgpt_remote_control
