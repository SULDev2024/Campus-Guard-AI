. "$PSScriptRoot/demo_common.ps1"
$results=@()
$initial=Read-DemoState
try { & "$PSScriptRoot/start_demo.ps1"; throw 'Duplicate start unexpectedly succeeded' } catch { if ($_.Exception.Message -notlike '*tracked demo is running*') { throw }; $results+='Duplicate start rejected without terminating the existing demo' }
& "$PSScriptRoot/stop_demo.ps1"
Start-Sleep -Milliseconds 700
foreach ($entry in $initial.processes) { if (Test-OwnedProcess $entry) { throw "Tracked process survived stop: $($entry.id)" } }
$results+='Stop removed all tracked processes, including Python worker'
if (!(Test-Path -LiteralPath $initial.database)) { throw 'Previous database was deleted' }
$results+='Previous database retained'
$listener=[System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,8021)
$listener.Start()
try {
    try { & "$PSScriptRoot/start_demo.ps1"; throw 'Occupied-port start unexpectedly succeeded' } catch { if ($_.Exception.Message -notlike '*Port 8021 is occupied*') { throw } }
    if (!$listener.Server.IsBound) { throw 'Unrelated listener was disturbed' }
    $results+='Occupied port rejected; unrelated test listener remained bound'
} finally { $listener.Stop() }
Push-Location (Join-Path $DemoRoot 'docs')
try { & "$PSScriptRoot/start_demo.ps1" } finally { Pop-Location }
$fresh=Read-DemoState
if ($fresh.database -eq $initial.database) { throw 'Restart reused prior database' }
Start-Sleep -Seconds 3
$base=$fresh.url+'/api/'
$status=Invoke-RestMethod ($base+'emergency/status')
$sessions=Invoke-RestMethod ($base+'dashboard/sessions')
$assistance=Invoke-RestMethod ($base+'emergency/assistance')
$exits=Invoke-RestMethod ($base+'emergency/exits')
$simulation=Invoke-RestMethod ($base+'simulation/status')
$overview=Invoke-RestMethod ($base+'dashboard/overview')
if (@($status.activeIncidents).Count -ne 0 -or $sessions.total -ne 0 -or @($assistance.requests).Count -ne 0 -or @($overview.overrides).Count -ne 0 -or @($exits.exits | Where-Object { !$_.available }).Count -ne 0 -or $simulation.scenario -ne 'normal') { throw 'Fresh start was not clean' }
$results+='Fresh GUID database from a different working directory: normal simulation, zero active incidents/sessions/assistance/overrides and both exits available'
@{checks=$results;errors=@();url=$fresh.url;database=$fresh.database;initialDatabaseRetained=(Test-Path $initial.database);status=$status;simulation=$simulation;exits=$exits;overview=$overview} | ConvertTo-Json -Depth 18 | Set-Content (Join-Path $DemoRoot 'data/stage8_4/lifecycle-results.json') -Encoding UTF8
$results
