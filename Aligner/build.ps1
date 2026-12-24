# Builds ..\upgraded-lyrics-aligner.js. Needs a Composer checkout with its packages installed:
#   git clone https://github.com/better-lyrics/composer
param([string]$Composer = (Join-Path $PSScriptRoot "..\..\composer"))
$ErrorActionPreference = "Stop"
$env:COMPOSER_DIR = (Resolve-Path $Composer).Path
Push-Location $env:COMPOSER_DIR
try { & ".\node_modules\.bin\vite.cmd" build --config (Join-Path $PSScriptRoot "vite.config.mjs") } finally { Pop-Location }
if ($LASTEXITCODE) { exit $LASTEXITCODE }
