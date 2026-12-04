. "$PSScriptRoot/demo_common.ps1"
$state = Read-DemoState
foreach ($entry in $state.processes) { if (!(Test-OwnedProcess $entry)) { throw "Tracked $($entry.role) is not running." } }
Wait-DemoUrl "$($state.url)/api/health" 10
$sensors=Invoke-RestMethod "$($state.url)/api/sensors" -TimeoutSec 10
if ($sensors.count -ne 90) { throw "Expected 90 sensors; got $($sensors.count)." }
Wait-DemoUrl $state.url 10
Write-Host "Healthy: $($state.url); $($sensors.count) virtual sensors; loopback-only processes."
