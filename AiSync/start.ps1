$ErrorActionPreference = "Stop"

$python = Join-Path $env:LOCALAPPDATA "UpgradedLyrics\ai\venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Run AiSync\setup.ps1 first." }

if (Get-NetTCPConnection -LocalPort 4877 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "The AI sync helper is already running."
} else {
    Start-Process -FilePath $python -ArgumentList "`"$(Join-Path $PSScriptRoot 'helper.py')`"" -WindowStyle Minimized
    Write-Host "Started the AI sync helper. Close its window to stop it."
}
