$ErrorActionPreference = "Stop"

$port = 8787
$prefix = "http://127.0.0.1:$port/"
$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add($prefix)
$listener.Start()

Write-Host "Upgraded Lyrics CORS proxy listening on $prefix"
Write-Host "Press Ctrl+C to stop."

try {
    while ($listener.IsListening) {
        $context = $listener.GetContext()
        $req = $context.Request
        $res = $context.Response

        $res.Headers.Add("Access-Control-Allow-Origin", "*")
        $res.Headers.Add("Access-Control-Allow-Methods", "GET, OPTIONS")
        $res.Headers.Add("Access-Control-Allow-Headers", "Authorization, Content-Type")

        if ($req.HttpMethod -eq "OPTIONS") {
            $res.StatusCode = 204
            $res.Close()
            continue
        }

        try {
            $rawUrl = $req.RawUrl
            if ($rawUrl.StartsWith("/proxy?url=")) {
                $encoded = $rawUrl.Substring("/proxy?url=".Length)
                $targetUrl = [System.Uri]::UnescapeDataString($encoded)
            } else {
                $targetUrl = "https://api.spicylyrics.org" + $rawUrl
            }

            $authHeader = $req.Headers["Authorization"]
            if ([string]::IsNullOrWhiteSpace($authHeader) -and $targetUrl.StartsWith("https://api.spicylyrics.org") -and -not [string]::IsNullOrWhiteSpace($env:SPICY_LYRICS_API_KEY)) {
                $authHeader = "Bearer $($env:SPICY_LYRICS_API_KEY)"
            }

            $headers = @{}
            if (-not [string]::IsNullOrWhiteSpace($authHeader)) {
                $headers["Authorization"] = $authHeader
            }

            $apiRes = Invoke-WebRequest -Uri $targetUrl -Headers $headers -UseBasicParsing -ErrorAction Stop
            $res.StatusCode = [int]$apiRes.StatusCode
            $res.ContentType = "application/json; charset=utf-8"
            $bytes = [System.Text.Encoding]::UTF8.GetBytes($apiRes.Content)
            $res.OutputStream.Write($bytes, 0, $bytes.Length)
        } catch [System.Net.WebException] {
            $webEx = $_.Exception
            if ($webEx.Response) {
                $errRes = $webEx.Response
                $res.StatusCode = [int]$errRes.StatusCode
                $reader = New-Object System.IO.StreamReader($errRes.GetResponseStream())
                $errBody = $reader.ReadToEnd()
                $bytes = [System.Text.Encoding]::UTF8.GetBytes($errBody)
                $res.ContentType = "application/json; charset=utf-8"
                $res.OutputStream.Write($bytes, 0, $bytes.Length)
            } else {
                $res.StatusCode = 502
                $bytes = [System.Text.Encoding]::UTF8.GetBytes('{"error":"Bad Gateway"}')
                $res.OutputStream.Write($bytes, 0, $bytes.Length)
            }
        } finally {
            $res.Close()
        }
    }
} finally {
    $listener.Stop()
}
