# Installs or updates the AI sync helper, then starts it in the background, now and at every login.
# Needs an NVIDIA graphics card, about 5 GB of downloads and 6 GB of disk space. Nothing else has to be installed.
# Braces keep these settings out of your own PowerShell window when the script is pasted from the README.
& {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue" # its progress bar makes Windows PowerShell download very slowly

    $aiDir = Join-Path $env:LOCALAPPDATA "UpgradedLyrics\ai"
    $scripts = Join-Path $aiDir "venv\Scripts"
    $python = Join-Path $scripts "python.exe"
    $helper = Join-Path $aiDir "helper.py"
    $modelDir = Join-Path $aiDir "model"

    function Invoke-Checked { param([string]$Exe, [string[]]$Arguments)
        & $Exe @Arguments
        if ($LASTEXITCODE -ne 0) { throw "Failed: $Exe $($Arguments -join ' ')" }
    }

    if (-not (Get-Command nvidia-smi -ErrorAction SilentlyContinue)) {
        throw "The AI sync helper needs an NVIDIA graphics card. Without one, use Composer Bridge (see the README)."
    }

    New-Item -ItemType Directory -Path $aiDir -Force | Out-Null
    if (-not (Test-Path $python)) {
        # The official Python as a plain zip, so there is no Python to install first.
        $base = Join-Path $aiDir "python"
        if (-not (Test-Path (Join-Path $base "tools\python.exe"))) {
            Write-Host "Downloading Python..."
            $zip = Join-Path $aiDir "python.zip"
            Invoke-WebRequest "https://api.nuget.org/v3-flatcontainer/python/3.12.10/python.3.12.10.nupkg" -OutFile $zip -UseBasicParsing
            Expand-Archive $zip $base -Force
            Remove-Item $zip
        }
        Invoke-Checked (Join-Path $base "tools\python.exe") @("-m", "venv", (Join-Path $aiDir "venv"))
    }

    Write-Host "Installing the AI. The first time, this downloads about 5 GB..."
    $pip = @("-m", "pip", "install", "--disable-pip-version-check", "--timeout", "120", "--retries", "10")
    Invoke-Checked $python ($pip + @("torch==2.9.1+cu126", "torchaudio==2.9.1+cu126", "--extra-index-url", "https://download.pytorch.org/whl/cu126"))
    Invoke-Checked $python ($pip + @(
        "hypersync @ https://github.com/HyperAGILab/HyperSync/archive/36edbe210f4b23fec8df24fa8dab26264db87fa6.zip",
        "proc-tap==1.1.1", "psutil", "winrt-runtime==4.2.1",
        "winrt-Windows.Media.Control", "winrt-Windows.Foundation", "winrt-Windows.Foundation.Collections", "winrt-Windows.Storage.Streams"))

    if (-not (Test-Path (Join-Path $modelDir "model.safetensors"))) {
        Invoke-Checked $python @("-c", "import sys; from huggingface_hub import snapshot_download; snapshot_download('HyperAGI/HyperSync-420M', revision='b2e501d5fd2ca4e0987a65d12f9951dfa946e3d2', local_dir=sys.argv[1])", $modelDir)
    }

    # Next to this script, or from GitHub when pasted.
    if ($PSScriptRoot) { Copy-Item (Join-Path $PSScriptRoot "helper.py") $helper -Force }
    else { Invoke-WebRequest "https://raw.githubusercontent.com/Upgraded-592/Upgraded-Lyrics/main/AiSync/helper.py" -OutFile $helper -UseBasicParsing }
    Invoke-Checked $python @($helper, "--test")

    $link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath("Startup")) "Upgraded Lyrics AI sync.lnk"))
    $link.TargetPath = Join-Path $scripts "pythonw.exe" # no window
    $link.Arguments = "`"$helper`""
    $link.WorkingDirectory = $aiDir
    $link.Save()

    # A running helper makes way for the new one.
    $old = Get-NetTCPConnection -LocalPort 4877 -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { Get-Process -Id $_.OwningProcess } | Where-Object ProcessName -like "python*"
    if ($old) { $old | Stop-Process -Force; $old | Wait-Process -Timeout 10 }
    Start-Process $link.FullName
    Write-Host "AI sync is ready. It runs in the background and starts with Windows."
}
