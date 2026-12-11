param(
    [ValidateSet("local", "remote", "dev")]
    [string]$Mode = "remote"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

function Stop-WithHelp([string]$Message) {
    Write-Host ""
    Write-Host "INSTALL FAILED: $Message" -ForegroundColor Red
    Write-Host "Check Python 3.11+, network access, and that PowerShell is in the extracted repository folder." -ForegroundColor Yellow
    exit 1
}

# Locate Python 3.11+.
$PythonExe = $null
$Launcher = Get-Command py -ErrorAction SilentlyContinue
if ($Launcher) {
    & py -3.11 --version *> $null
    if ($LASTEXITCODE -eq 0) { $PythonExe = "py" }
}
if (-not $PythonExe) {
    $PythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($PythonCommand) {
        & python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)" *> $null
        if ($LASTEXITCODE -eq 0) { $PythonExe = "python" }
    }
}
if (-not $PythonExe) {
    Stop-WithHelp "Python 3.11+ not found. Install Python 3.11 or newer and enable PATH/the Python launcher."
}

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "[1/4] Creating project-local virtual environment..."
    if ($PythonExe -eq "py") { & py -3.11 -m venv .venv }
    else { & python -m venv .venv }
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $VenvPython)) {
        Stop-WithHelp "Could not create .venv. Repair Python and ensure venv/ensurepip are installed."
    }
} else {
    Write-Host "[1/4] Reusing existing .venv..."
}

Write-Host "[2/4] Checking pip..."
& $VenvPython -m ensurepip --upgrade *> $null
if ($LASTEXITCODE -ne 0) { Stop-WithHelp "pip bootstrap failed in .venv." }

$Extra = switch ($Mode) {
    "local" { ".[desktop]" }
    "dev" { ".[desktop,remote,dev]" }
    default { ".[desktop,remote]" }
}

Write-Host "[3/4] Installing $Mode dependencies (automatic retries enabled)..."
& $VenvPython -m pip install --disable-pip-version-check --retries 4 --timeout 30 -e $Extra
if ($LASTEXITCODE -ne 0) {
    Stop-WithHelp "Dependency installation failed. Retry on a stable network; configure your approved pip proxy if required."
}

Write-Host "[4/4] Verifying package import..."
& $VenvPython -c "import chatgpt_remote_control; print('Package import: OK')"
if ($LASTEXITCODE -ne 0) { Stop-WithHelp "Installed package import check failed." }

Write-Host ""
Write-Host "Installation completed successfully." -ForegroundColor Green
Write-Host "Python environment: $VenvPython"
Write-Host "Mode: $Mode"
Write-Host "Start local agent: .\.venv\Scripts\python.exe -m chatgpt_remote_control"
if ($Mode -eq "remote") {
    Write-Host "Remote mode also requires CHATGPT_RC_RELAY_URL and CHATGPT_RC_DEVICE_TOKEN."
    Write-Host "Start remote agent: .\.venv\Scripts\python.exe -m chatgpt_remote_control.remote_agent"
}
