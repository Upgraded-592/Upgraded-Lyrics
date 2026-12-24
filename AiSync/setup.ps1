$ErrorActionPreference = "Stop"

# One-time setup: about 5 GB of downloads and more once unpacked. Needs Python 3.12, Git and an NVIDIA graphics card.
$aiDir = Join-Path $env:LOCALAPPDATA "UpgradedLyrics\ai"
$python = Join-Path $aiDir "venv\Scripts\python.exe"
$modelDir = Join-Path $aiDir "model"

function Invoke-Checked { param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed: $Exe $($Arguments -join ' ')" }
}

New-Item -ItemType Directory -Path $aiDir -Force | Out-Null
if (-not (Test-Path $python)) { Invoke-Checked "py" @("-3.12", "-m", "venv", (Join-Path $aiDir "venv")) }

$pip = @("-m", "pip", "install", "--disable-pip-version-check", "--timeout", "120", "--retries", "10")
Invoke-Checked $python ($pip + @("torch==2.9.1+cu126", "torchaudio==2.9.1+cu126", "--extra-index-url", "https://download.pytorch.org/whl/cu126"))
Invoke-Checked $python ($pip + @(
    "git+https://github.com/HyperAGILab/HyperSync.git@36edbe210f4b23fec8df24fa8dab26264db87fa6",
    "proc-tap==1.1.1", "psutil", "winrt-runtime==4.2.1",
    "winrt-Windows.Media.Control", "winrt-Windows.Foundation", "winrt-Windows.Foundation.Collections", "winrt-Windows.Storage.Streams"))

if (-not (Test-Path (Join-Path $modelDir "model.safetensors"))) {
    Invoke-Checked $python @("-c", "import sys; from huggingface_hub import snapshot_download; snapshot_download('HyperAGI/HyperSync-420M', revision='b2e501d5fd2ca4e0987a65d12f9951dfa946e3d2', local_dir=sys.argv[1])", $modelDir)
}

Invoke-Checked $python @((Join-Path $PSScriptRoot "helper.py"), "--test")
Write-Host "AI sync is ready. Run AiSync\start.ps1 to start the helper."
