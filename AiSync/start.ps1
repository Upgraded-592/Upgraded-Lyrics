$ErrorActionPreference = "Stop"

# Setup starts the helper at every login; this starts it again after you ended it.
$aiDir = Join-Path $env:LOCALAPPDATA "UpgradedLyrics\ai"
$helper = Join-Path $aiDir "helper.py"
if (-not (Test-Path $helper)) { throw "Run AiSync\setup.ps1 first." }

if (Get-NetTCPConnection -LocalPort 4877 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "The AI sync helper is already running."
} else {
    Start-Process -FilePath (Join-Path $aiDir "venv\Scripts\pythonw.exe") -ArgumentList "`"$helper`""
    Write-Host "Started the AI sync helper in the background."
}
