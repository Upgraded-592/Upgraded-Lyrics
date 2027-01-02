# Opens TBML Composer. Composer Bridge only answers pages from addresses on its list, and localhost:5175 is on it
# by default, so YouTube links work here and not when index.html is opened as a file.
$ErrorActionPreference = "Stop"
$port = 5175
$listener = [System.Net.HttpListener]::new()
$listener.Prefixes.Add("http://localhost:$port/")
try { $listener.Start() } catch { Write-Host "Already running, or port $port is in use."; Start-Process "http://localhost:$port/"; exit }
Start-Process "http://localhost:$port/"
Write-Host "TBML Composer: http://localhost:$port/  (close this window to stop)"
while ($true) {
    $context = $listener.GetContext()
    $page = [System.IO.File]::ReadAllBytes((Join-Path $PSScriptRoot "index.html"))
    $context.Response.ContentType = "text/html; charset=utf-8"
    try { $context.Response.OutputStream.Write($page, 0, $page.Length); $context.Response.Close() } catch { }
}
