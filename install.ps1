$ErrorActionPreference = "Stop"

$apiKey = $env:SPICY_LYRICS_API_KEY
if ([string]::IsNullOrWhiteSpace($apiKey)) {
    Write-Error "SPICY_LYRICS_API_KEY environment variable is not set."
    exit 1
}

$spicetifyExtDir = Join-Path $env:APPDATA "spicetify\Extensions"
if (-not (Test-Path $spicetifyExtDir)) {
    New-Item -ItemType Directory -Path $spicetifyExtDir -Force | Out-Null
}

$sourceFile = Join-Path $PSScriptRoot "upgraded-lyrics.js"
$targetFile = Join-Path $spicetifyExtDir "upgraded-lyrics.js"

$content = Get-Content -Path $sourceFile -Raw -Encoding UTF8
$escapedKey = $apiKey.Replace('\', '\\').Replace('"', '\"')
$content = $content -replace 'const DEFAULT_SPICY_LYRICS_API_KEY = "";', "const DEFAULT_SPICY_LYRICS_API_KEY = `"$escapedKey`";"

Set-Content -Path $targetFile -Value $content -Encoding UTF8
Write-Host "Installed upgraded-lyrics.js with SPICY_LYRICS_API_KEY to $targetFile"

spicetify apply

