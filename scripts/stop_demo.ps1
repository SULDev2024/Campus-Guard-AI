. "$PSScriptRoot/demo_common.ps1"
$state = Read-DemoState
foreach ($entry in $state.processes) {
    if (Test-OwnedProcess $entry) { Stop-Process -Id $entry.id; Write-Host "Stopped tracked $($entry.role) PID $($entry.id)." }
    else { Write-Host "Skipped absent or reused PID $($entry.id)." }
}
Write-Host 'Database and history retained. Next start uses a new isolated database.'
