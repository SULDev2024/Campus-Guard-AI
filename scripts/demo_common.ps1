$ErrorActionPreference = 'Stop'
$DemoRoot = Split-Path $PSScriptRoot -Parent
$DemoState = Join-Path $DemoRoot 'data/demo/processes.json'
function Read-DemoState {
    if (!(Test-Path -LiteralPath $DemoState)) { throw 'No tracked demo. Run scripts/start_demo.ps1 first.' }
    Get-Content -LiteralPath $DemoState -Raw | ConvertFrom-Json
}
function Test-OwnedProcess($entry) {
    $process = Get-Process -Id $entry.id -ErrorAction SilentlyContinue
    if (!$process) { return $false }
    try {
        if (!$process.StartTime) { return $false }
        return $process.StartTime.ToUniversalTime().ToString('o') -eq $entry.started
    } catch { return $false }
}
function Wait-DemoUrl([string]$url, [int]$seconds = 90) {
    $deadline = (Get-Date).AddSeconds($seconds)
    do {
        try { if ((Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3).StatusCode -eq 200) { return } } catch {}
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $deadline)
    throw "Readiness timeout: $url. Inspect data/demo/*.log."
}
