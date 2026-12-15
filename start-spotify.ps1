$ErrorActionPreference = "Stop"

# Start C# LyricsServer in the background if port 6969 is not already listening
$listening = Get-NetTCPConnection -LocalPort 6969 -State Listen -ErrorAction SilentlyContinue
if (-not $listening) {
    $serverProj = Join-Path $PSScriptRoot "LyricsServer\LyricsServer.csproj"
    Start-Process -FilePath "dotnet" -ArgumentList "run --project `"$serverProj`"" -WindowStyle Minimized
    Write-Host "Started LyricsServer on port 6969."
} else {
    Write-Host "LyricsServer is already running on port 6969."
}

# Launch Spotify
Start-Process "spotify:"
