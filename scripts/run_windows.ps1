param(
    [ValidateSet("local", "remote")]
    [string]$Mode = "local"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

# This is a source-run workflow: no MSI, EXE installer, or admin rights.
# Python 3.11+ must already be available on PATH through py.exe or python.exe.
$Python = $null
$Launcher = Get-Command py -ErrorAction SilentlyContinue
if ($Launcher) {
    & py -3.11 --version *> $null
    if ($LASTEXITCODE -eq 0) { $Python = "py -3.11" }
}
if (-not $Python) {
    $PythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($PythonCommand) {
        & python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)" 
        if ($LASTEXITCODE -eq 0) { $Python = "python" }
    }
}
if (-not $Python) {
    throw "Python 3.11+ is required. Install Python separately, then rerun this script. This project does not use a Windows installer package."
}

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating a project-local virtual environment..."
    if ($Python -eq "py -3.11") { & py -3.11 -m venv .venv }
    else { & python -m venv .venv }
    if ($LASTEXITCODE -ne 0) { throw "Could not create the virtual environment." }
}

$Extra = if ($Mode -eq "remote") { ".[desktop,remote]" } else { ".[desktop]" }
Write-Host "Installing Python dependencies into .venv (no MSI/EXE installer)..."
& $VenvPython -m pip install --disable-pip-version-check -e $Extra
if ($LASTEXITCODE -ne 0) { throw "Dependency setup failed." }

if ($Mode -eq "local") {
    $Bytes = New-Object byte[] 32
    $Rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $Rng.GetBytes($Bytes) } finally { $Rng.Dispose() }
    $env:CHATGPT_RC_TOKEN = [BitConverter]::ToString($Bytes).Replace("-", "")
    Write-Host "Local agent token (keep private):" -ForegroundColor Yellow
    Write-Host $env:CHATGPT_RC_TOKEN -ForegroundColor Yellow
    Write-Host "Starting loopback-only local agent. Press Ctrl+C to stop."
    & $VenvPython -m chatgpt_remote_control
}
else {
    if (-not $env:CHATGPT_RC_RELAY_URL -or -not $env:CHATGPT_RC_DEVICE_TOKEN) {
        throw "Set CHATGPT_RC_RELAY_URL and CHATGPT_RC_DEVICE_TOKEN before using -Mode remote."
    }
    if (-not $env:CHATGPT_RC_DEVICE_ID) { $env:CHATGPT_RC_DEVICE_ID = $env:COMPUTERNAME }
    Write-Host "Connecting outbound to WSS relay as $env:CHATGPT_RC_DEVICE_ID"
    & $VenvPython -m chatgpt_remote_control.remote_agent
}
