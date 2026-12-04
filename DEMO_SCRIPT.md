# CampusGuard AI live demonstration

## Prepare before judges arrive

Use Windows, installed Python 3.12, Node 22 and Chrome or Edge with WebGL enabled. Install dependencies beforehand using README; nothing downloads at demo startup. Plug in power, close unnecessary applications manually, set browser zoom to 100%, use a 1440×900 or larger desktop window and leave hardware acceleration enabled if available. Software-rendered measurements are slower. This is a fictional simulation, not certified emergency guidance.

From the project root:

```powershell
cd F:\CampusGuard-AI
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
```

Open **http://127.0.0.1:5182**. API: http://127.0.0.1:8021. Each start creates a fresh `data/demo/demo-<GUID>.sqlite3`; older files are retained. Check logs under `data/demo/`. Do not run automated scenario tests during the live presentation. Clear/reload the browser page after a restart so old process-local assistant confirmations and student sessions are discarded. Ensure the assistant provider is default deterministic (unset CAMPUSGUARD_ASSISTANT_PROVIDER or set it to deterministic).

## Five-minute standard sequence

| Time | Exact action | Expected result and words to say |
|---|---|---|
| 0:00 | Open Student Navigation. Drag to orbit, right-drag to pan, wheel to zoom. Select All floors / Fit building. | Three modeled floors and 18 classrooms. “This is one fictional campus building with a shared digital twin.” |
| 0:25 | Set the normal route From/current-location selector to Room 101. Open Campus Assistant; submit `Take me from Room 101 to Room 306`. | Actual backend route, arrows, outlined green path, distance/time and vertical transition instructions. Say the explicit source; selecting a room is not indoor positioning. |
| 0:55 | Close assistant, use Show Full Route / Fit Route. | Inspect all involved floors. Normal shortest routing can use the ordinary elevator; this is normal navigation, not evacuation. |
| 1:10 | Switch to Control Center, then Sensor Monitoring. | 90 virtual sensors update, normally about once a second. “These are simulated sensor readings, not installed hardware.” |
| 1:30 | Simulation Lab → fire location Room 203 → Simulate fire. | Allow 5–30 seconds, up to 90 on a busy machine. Detector requires persistent temperature/smoke evidence. Watch Incident Management, then open Control Center and Hazard View. Do not describe scenario activation itself as detection. |
| 2:00 | Switch Student Navigation. Expand emergency section; location Room 306, standard profile; Start Emergency Navigation. | A current modeled emergency route uses an actual staircase. Read which one: `stair-east` = Stair B / East, `stair-west` = Stair A / West. Never assume a fixed choice. |
| 2:25 | Control Center → Simulation Lab → administrator availability control: select the staircase reported by that route, click Administrator override: close selected element. Then Evacuation Monitoring, select the Room 306 session / show route. | Version increases, old guidance invalidates before replacement, alternative staircase is used. “This closure is an explicit administrator simulation override, separate from fire detection.” |
| 2:55 | Simulation Lab: close the remaining staircase with the same control. Return to Student Navigation. | No available modeled evacuation route; green guidance clears. “The system withholds a path instead of inventing one.” |
| 3:20 | End emergency session. Reset emergency overrides. Set Room 306 and step-free profile; Start Emergency Navigation; Request assistance. | Assistance required, no upper-floor step-free emergency path, no green path. Explicit request stores a LOCAL simulated request. No responder is contacted. |
| 3:50 | Control Center → Assistance Center. | Actual Room 306 request appears. Acknowledge and resolve it for local lifecycle illustration if time permits. |
| 4:10 | Scientific Evaluation. Show routing/prohibited edges, detection and assistant charts. | “Zero prohibited traversals in the tested dynamic snapshots; 48 false outlier positives and five missed outliers; 13 assistant task failures are retained.” |
| 4:40 | End student emergency session. Simulation Lab: reset sensor simulation and emergency overrides. Wait for incident recovery. | Reset is not database deletion. Historical rows remain. Resolve any local assistance. For a guaranteed clean next run, use the stop/start procedure below. |

Room 203 fire + Room 306 evacuation is intentional: classroom evidence does not claim a precisely located stair fire. The simulated fire demonstrates real sensor-based detection; explicit closure demonstrates graph rerouting. A normal route may use an elevator; emergency routing always excludes ordinary elevators. A staircase choice depends on current permitted edges and modeled congestion, so close the reported stair.

## Three-minute short version

0:00–0:35 twin and explicit assistant Room 101 → Room 306; 0:35–1:10 Sensor Monitoring, Room 203 fire and actual incident; 1:10–2:10 Room 306 standard emergency route, close used stair, close remaining stair and show no route; 2:10–2:40 upper-floor step-free request and administrator assistance; 2:40–3:00 one routing chart, limitations, then reset. Start fire early and talk about architecture while evidence accumulates. If detection has not occurred, say it is still waiting; use the verified screenshot backup instead of claiming success. All 18 steps are expanded in the standard sequence.

## Ten-minute detailed version

0–2 min twin, room/floor selection, normal route and normal step-free elevator preference; 2–3 min real telemetry, missing/offline semantics; 3–5 min Room 203 fire, supporting readings, incident acknowledgment and Hazard View; 5–7 min emergency session, used-stair closure, automatic alternative and both-stairs no route; 7–8 min upper-floor step-free and local assistance lifecycle; 8–9 min scientific baselines, sample versus incident metrics and failed assistant cases; 9–10 min architecture, security limitations and reset. Optionally show shaking only after the core sequence: it pauses guidance and requires recovery plus explicit simulated post-shaking clearance. Never rush that recovery during the short demo.

## Reset without deleting data

In-place reset uses existing APIs/UI: end active evacuation sessions, reset sensor simulation, reset emergency overrides, resolve local assistance, wait for active incidents to recover on fresh normal telemetry. If shaking was used, record simulated post-shaking clearance only after shaking stops. Acknowledgment alone does not resolve an incident. This preserves incident/session history. For a deterministic clean start:

```powershell
.\scripts\stop_demo.ps1
.\scripts\start_demo.ps1
```

This retains the previous database and starts a new one. It does not erase user data or the scientific artifacts. A browser refresh is required. The script tracks PID plus process creation time, including the Windows Python worker, and never kills an unrelated port owner.

## Manual startup fallback

Terminal 1, from project root (new GUID database each run):

```powershell
$env:CAMPUSGUARD_SENSOR_DB = Join-Path (Get-Location) ('data/demo/manual-' + [guid]::NewGuid().ToString('N') + '.sqlite3')
$env:CAMPUSGUARD_SENSOR_SEED='701'
$env:CAMPUSGUARD_ASSISTANT_PROVIDER='deterministic'
cd backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8021
```

Terminal 2, from project root:

```powershell
cd frontend
$env:CAMPUSGUARD_API_TARGET='http://127.0.0.1:8021'
node node_modules/vite/bin/vite.js build
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5182 --strictPort --bypass-lock
```

Stop manual servers with Ctrl+C in their own terminals; demo scripts do not own them.

## Troubleshooting and backup

Port occupied: stop your own known server or pass `-BackendPort 8022 -FrontendPort 5183`; use the printed URL. Dependencies missing: use README installation while online beforehand. PowerShell policy blocks scripts: use a permitted terminal policy or exact manual commands; no machine policy changes are made. Build advisory >500 kB is recorded and does not mean failure. Readiness failure: inspect `data/demo/backend-error.log`, `frontend-error.log`, `build.log`; run check_demo. Blank twin: enable WebGL, reload, use Fit building; do not claim 60 FPS. Delayed telemetry: wait for Connected/fresh timestamp; do not mistake stale readings for zero. Missing route: verify correct profile, current incidents, overrides and clearance. Do not lower detection thresholds to speed a demo.

If live recovery takes too long, open `submission/screenshots/INDEX.md`, follow the same sequence using the real captures, show `submission/api-examples/` and `submission/charts/INDEX.md`. Identify screenshots as saved demonstrations and timings as recorded measurements. The backup requires no server/internet. No video is promised; see submission README for actual recording status.
