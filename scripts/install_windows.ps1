$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
if (-not $PythonLauncher) {
    throw "Python Launcher (py.exe) was not found. Install Python 3.11+ from python.org, then rerun this script."
}

Write-Host "Creating project virtual environment..."
py -3.11 -m venv .venv
if ($LASTEXITCODE -ne 0) {
    throw "Could not create .venv. Confirm Python 3.11 is installed."
}

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
Write-Host "Upgrading pip and installing desktop and remote-agent dependencies..."
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }

& $VenvPython -m pip install -e ".[desktop,remote]"
if ($LASTEXITCODE -ne 0) { throw "Project dependency installation failed." }

Write-Host ""
Write-Host "Installation complete."
Write-Host "Next: run .\scripts\start_agent.ps1"
