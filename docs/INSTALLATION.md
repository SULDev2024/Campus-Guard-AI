# Installation and operation

The verified environment is Windows PowerShell, Python 3.12 and Node.js 22.19.0 with npm. Vite requires Node `^20.19.0 || >=22.12.0`; Node 22 is used for CI. A WebGL-capable browser is required. Linux/macOS commands below are portable manual startup instructions, but those operating systems have not been validated in this workspace.

## Windows PowerShell

```powershell
git clone https://github.com/SULDev2024/Campus-Guard-AI.git
cd Campus-Guard-AI
py -3.12 -m venv backend/.venv
& backend/.venv/Scripts/python.exe -m pip install -r requirements.txt
Push-Location frontend
npm ci
Pop-Location
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
```

Open **http://127.0.0.1:5182**. The API is **http://127.0.0.1:8021**. Dependencies require network access for initial installation; default application operation uses local services. No API key is required. The launcher selects deterministic assistant mode, seed 701, creates the SQLite schema and a fresh GUID database, builds the frontend and binds loopback. Old databases remain local.

```powershell
Invoke-RestMethod http://127.0.0.1:8021/api/health
.\scripts\stop_demo.ps1
```

The health response has `status: ok`. Stop only terminates tracked processes after PID/creation-time checks. Manual servers should be stopped with Ctrl+C in their own terminals.

## Manual startup

Backend terminal from repository root:

```powershell
$env:CAMPUSGUARD_ASSISTANT_PROVIDER = 'deterministic'
cd backend
& ./.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8021
```

Frontend terminal from repository root:

```powershell
cd frontend
$env:CAMPUSGUARD_API_TARGET = 'http://127.0.0.1:8021'
npm run dev -- --host 127.0.0.1 --port 5182 --strictPort
```

## Linux/macOS manual commands (not locally validated)

```sh
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r requirements.txt
cd frontend
npm ci
```

Backend terminal: `cd backend && CAMPUSGUARD_ASSISTANT_PROVIDER=deterministic .venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8021`.
Frontend terminal: `cd frontend && CAMPUSGUARD_API_TARGET=http://127.0.0.1:8021 npm run dev -- --host 127.0.0.1 --port 5182 --strictPort`.

## Configuration and troubleshooting

Optional `CAMPUSGUARD_SENSOR_DB` sets the local SQLite path; `CAMPUSGUARD_SENSOR_SEED` sets reproducible simulator randomness; `CAMPUSGUARD_SENSOR_INTERVAL` sets update cadence; `CAMPUSGUARD_SENSOR_RETENTION_HOURS` controls telemetry retention. The launcher supplies its own demo database. `.env` files are not automatically loaded by the documented Python invocation; set variables in the shell.

Missing environment: create `backend/.venv` and install requirements. Missing frontend packages: run `npm ci` in `frontend`. Occupied port: inspect the owner or select alternate `-BackendPort` / `-FrontendPort` launcher arguments; scripts do not terminate unrelated listeners. WebGL failure: enable browser graphics or use a capable local browser. Slow initial detection startup may include local model training. Chunk-size build advisories are retained. If simulation state is confusing, reset it using the demo guide or stop/start a fresh database and reload the browser.

## Verification

```powershell
Push-Location backend
& ./.venv/Scripts/python.exe -m unittest discover -s tests -v
& ./.venv/Scripts/python.exe -m compileall -q main.py dashboard.py assistant detection emergency evaluation navigation sensors tests
Pop-Location
Push-Location frontend
npm run build
node verify-restoration-regressions.mjs
node verify-restored-campus.mjs
Pop-Location
python scripts/verify_repository.py
```

Browser suites require installed Google Chrome, Playwright dependencies from npm, and an isolated running demo at the default ports with zero active sessions. They mutate simulated state. Run sequentially. Original historical evidence is retained locally; the publication verification used separate output paths.
