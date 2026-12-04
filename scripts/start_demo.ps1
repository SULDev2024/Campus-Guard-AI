param([int]$BackendPort = 8021, [int]$FrontendPort = 5182)
. "$PSScriptRoot/demo_common.ps1"
if ($BackendPort -eq $FrontendPort -or $BackendPort -lt 1024 -or $BackendPort -gt 65535 -or $FrontendPort -lt 1024 -or $FrontendPort -gt 65535) { throw 'Use two distinct ports in 1024..65535.' }
$python = Join-Path $DemoRoot 'backend/.venv/Scripts/python.exe'
$vite = Join-Path $DemoRoot 'frontend/node_modules/vite/bin/vite.js'
if (!(Test-Path $python)) { throw 'Missing backend/.venv. See README installation commands.' }
if (!(Test-Path $vite)) { throw 'Missing frontend dependencies. Run npm ci from frontend.' }
$ErrorActionPreference='Continue'
& $python -c 'import fastapi,uvicorn,networkx,numpy,sklearn,matplotlib'
$dependencyExit=$LASTEXITCODE
$ErrorActionPreference='Stop'
if ($dependencyExit -ne 0) { throw 'Backend dependency check failed; install requirements.txt into backend/.venv.' }
$node = (Get-Command node -ErrorAction Stop).Source
if (Test-Path $DemoState) {
    $previous = Read-DemoState
    foreach ($entry in $previous.processes) { if (Test-OwnedProcess $entry) { throw 'A tracked demo is running. Check or stop it first.' } }
}
foreach ($port in @($BackendPort,$FrontendPort)) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,$port)
    try { $listener.Start() } catch { throw "Port $port is occupied. Nothing was terminated. Choose other ports." } finally { $listener.Stop() }
}
$folder = Join-Path $DemoRoot 'data/demo'
New-Item -ItemType Directory -Force $folder | Out-Null
$database = Join-Path $folder ("demo-" + [guid]::NewGuid().ToString('N') + '.sqlite3')
$state = @{ backendPort=$BackendPort; frontendPort=$FrontendPort; url="http://127.0.0.1:$FrontendPort"; database=$database; processes=@() }
$oldDb=$env:CAMPUSGUARD_SENSOR_DB; $oldSeed=$env:CAMPUSGUARD_SENSOR_SEED; $oldTarget=$env:CAMPUSGUARD_API_TARGET
$oldProvider=$env:CAMPUSGUARD_ASSISTANT_PROVIDER
try {
    $env:CAMPUSGUARD_SENSOR_DB=$database; $env:CAMPUSGUARD_SENSOR_SEED='701'; $env:CAMPUSGUARD_API_TARGET="http://127.0.0.1:$BackendPort"
    $env:CAMPUSGUARD_ASSISTANT_PROVIDER='deterministic'
    Push-Location (Join-Path $DemoRoot 'frontend')
    try {
        $ErrorActionPreference='Continue'
        & $node $vite build *> (Join-Path $folder 'build.log')
        $buildExit=$LASTEXITCODE
        $ErrorActionPreference='Stop'
        if ($buildExit -ne 0) { throw 'Production build failed. See data/demo/build.log.' }
    } finally { $ErrorActionPreference='Stop'; Pop-Location }
    $backend = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','main:app','--host','127.0.0.1','--port',"$BackendPort") -WorkingDirectory (Join-Path $DemoRoot 'backend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $folder 'backend.log') -RedirectStandardError (Join-Path $folder 'backend-error.log')
    $state.processes += @{id=$backend.Id; started=$backend.StartTime.ToUniversalTime().ToString('o'); role='backend'}
    $state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $DemoState -Encoding UTF8
    Start-Sleep -Milliseconds 300
    # Windows venv python.exe can launch the base interpreter as its child.
    foreach ($child in @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$($backend.Id)")) {
        $owned = Get-Process -Id $child.ProcessId -ErrorAction Stop
        $state.processes = @(@{id=$owned.Id; started=$owned.StartTime.ToUniversalTime().ToString('o'); role='backend-worker'}) + @($state.processes)
    }
    $state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $DemoState -Encoding UTF8
    Wait-DemoUrl "http://127.0.0.1:$BackendPort/api/health"
    $frontend = Start-Process -FilePath $node -ArgumentList @('node_modules/vite/bin/vite.js','preview','--host','127.0.0.1','--port',"$FrontendPort",'--strictPort','--bypass-lock') -WorkingDirectory (Join-Path $DemoRoot 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $folder 'frontend.log') -RedirectStandardError (Join-Path $folder 'frontend-error.log')
    $state.processes += @{id=$frontend.Id; started=$frontend.StartTime.ToUniversalTime().ToString('o'); role='frontend'}
    $state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $DemoState -Encoding UTF8
    Wait-DemoUrl "$($state.url)/api/health"
    Wait-DemoUrl $state.url
    & "$PSScriptRoot/check_demo.ps1"
    Write-Host "Demo ready: $($state.url)"
    Write-Host "Fresh isolated database: $database (previous databases retained)."
} catch {
    foreach ($entry in $state.processes) { if (Test-OwnedProcess $entry) { Stop-Process -Id $entry.id } }
    throw
} finally { $env:CAMPUSGUARD_SENSOR_DB=$oldDb; $env:CAMPUSGUARD_SENSOR_SEED=$oldSeed; $env:CAMPUSGUARD_API_TARGET=$oldTarget; $env:CAMPUSGUARD_ASSISTANT_PROVIDER=$oldProvider }
