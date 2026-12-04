"""Package an explicit source/evidence allowlist. Never include local runtime state."""
from pathlib import Path
import json,hashlib,shutil,re,zipfile,statistics
R=Path(__file__).resolve().parents[1];S=R/'submission';D=R/'data/stage8_4'
def read(p):return json.loads((R/p).read_text(encoding='utf-8-sig'))
def write(p,t):(R/p).write_text(t.strip()+'\n',encoding='utf-8')
baseline=read('data/stage8_3/scientific-artifact-hashes.json')
bad=[p for p,h in baseline.items() if hashlib.sha256((R/p).read_bytes()).hexdigest()!=h];assert not bad
checks={}
for name,path in {'browser':'data/stage8_4/browser-results.json','assistant':'screenshots/stage8.4-browser-results.json','isolation':'screenshots/stage8.4-session-isolation-results.json','confirmation':'screenshots/stage8.4-confirmation-results.json','recovery':'data/stage8_4/recovery-results.json','final_states':'data/stage8_4/final-state-results.json','rehearsal':'data/stage8_4/rehearsal-results.json','startup_lifecycle':'data/stage8_4/lifecycle-results.json'}.items():
    obj=read(path);assert not obj.get('errors'),(name,obj.get('errors'));assert obj.get('passed',True)
    checks[name]={'path':path,'groups':len(obj.get('checks',[])),'passed':True}
assert not read('data/stage8_4/final-measurements.json')['errors']
assert read('data/stage8_4/backend-status.json')=={'tests':0,'compile':0}
performance=read('data/stage8_4/final-performance-summary.json')
rows='\n'.join(f'| {k} | {v["groups"] or "supplementary"} | Passed | `{v["path"]}` |' for k,v in checks.items())
shotpaths='\n'.join(f'- `{p.relative_to(R).as_posix()}`' for p in sorted((S/'screenshots').glob('*.png')))
chartpaths='\n'.join(f'- `{p.relative_to(R).as_posix()}`' for p in sorted((S/'charts').glob('*.png')))
write('STAGE8_4_REPORT.md',f'''# Stage 8.4 final release verification

## 1. Final status

CampusGuard AI remains the existing functional hackathon MVP. Stage 8.4 adds reliable project-local Windows startup, isolated fresh demo databases, release verification and submission content. No major feature, UI redesign, graph change, detector threshold change or parser tuning was introduced. Final demonstration URL: **http://127.0.0.1:5182**; API loopback8021. The release is a local simulation, not certified emergency guidance.

## 2. Functionality audited

Read README and all six available stage reports (6,7,8.1,8.2,8.3 plus this release), EVALUATION_REPORT, HACKATHON_RESULTS and PERFORMANCE_OPTIMIZATION_REPORT; actual source and raw results were inspected. Earlier stages are represented by their implementation/README where no separate stage report exists. Interactive twin, room/floor selection, normal/multi-floor routes, accessibility,90 virtual sensors/live WS, Isolation Forest, fire/shaking rules, risk, incident lifecycle, emergency sessions, rerouting/no-route, local assistance, all administrator pages, offline assistant, saved scientific results and Simulation Lab remain available. Browser and backend checks below exercise them.

## 3. Continuous demo rehearsal

`frontend/rehearse-stage8-4.mjs` drives the actual UI through all18 requested steps: explicit Room101→306 assistant navigation; live sensors; Room203 simulated fire with polled actual incident; Hazard View; Room306 standard emergency session; native labeled closure of the route's reported stair; versioned alternative; both stairs unavailable; upper-floor step-free assistance; administrator request; scientific results; in-place reset. Saved real API responses: `submission/api-examples/live-rehearsal.json`; result: `data/stage8_4/rehearsal-results.json`. The fire location is intentionally a classroom; the explicit stair closure is not misrepresented as precisely located sensor detection. Used stair is read from the current route, not hardcoded.

## 4. Backend and compilation

All133 existing tests pass in `backend/.venv` (log `data/stage8_4/backend-tests.log`). Python compilation passed (`compile.log`, `backend-status.json`). Initial clean-venv run exposed missing Matplotlib and one test error; pinned requirements were installed into the existing project-local venv and the entire suite rerun successfully. No global software was installed.

## 5. Production build

Production build passed as part of tested startup. Log: `data/stage8_4/frontend-build.log` (copy of demo build output). Total emitted JS **{performance['total_js']} bytes**, initial JS **{performance['initial_js']} bytes**, largest chunk **{performance['largest_js']} bytes**. Main engine >500kB advisory remains. Stage8.3 total JS rose735432→764318 (+28886); this is not hidden. No warning threshold was raised.

## 6. Browser and startup verification

| Check | Groups | Result | Evidence |
|---|---|---|---|
{rows}

Main browser checks include student/admin at seven viewport sizes (1920×1080,1440×900,1366×768,1024×768,768×1024,390×844,360×800), actual mouse/touch orbit, room raycast, route arrows/outline/transition alignment, delayed-response guard, reconnect, one renderer, real fire/rerouting/no-route and scientific states. Assistant flows include shaking, confirmations and independent contexts. Recovery checks intentionally inject HTTP/chunk faults and verify retry; expected injected failures are not reported as spontaneous application defects. Final saved error arrays are empty. This is not exhaustive real-device/accessibility certification.

Startup lifecycle checks reject duplicate start and occupied port, leave an unrelated test listener bound, stop only tracked PID/creation-time matches including the Windows Python worker, retain the old database, start from a different working directory and confirm a fresh normal state with zero active incidents/sessions/assistance/overrides and available exits. Vite's project process lock needs explicit --bypass-lock for this separate preview; no earlier preview was killed. Early exploratory startup failed before handling the advisory stderr/lock; scripts were corrected and lifecycle reverified. Previous demo data is never deleted.

## 7. Scientific findings

Recomputed raw values agree with historical summaries.19 routing families/324 source-scenario pairs/6210 method snapshots. Dynamic1425 eligible returns,645 correct withheld results,zero prohibited traversals; shortest2240/static1200 prohibited traversals. Rules and hybrid both detect9/9 designed incidents in36 sequences each. Outlier835TP/2352TN/48FP/5FN; P0.9456/R0.9940/F10.9692/FPR0.0200. Assistant100/111 intents and98/111 exact tasks;13 failed tasks retained. Separate incident/sample tasks and limitations are explained in FINAL_HACKATHON_RESULTS.md; `evidence-audit.json` checks CSV/JSON values, counts and hashes. No experimental rerun overwrote frozen evidence.

## 8. Fresh performance verification

Windows11 build26200, Dell Latitude7300, Intel i7-8665U4cores/8logical, about17GB physical RAM; Python3.12.10; Node22.19.0; Chrome158.0.8127.89; headless SwiftShader software GPU,1440×900,DPR1. Hardware source: cpu.json/hardware.json. Actual browser field/version and all bundle files appear in final-measurements.json. No hardware-GPU measurement or60FPS claim.

Three page loads mean **{performance['loads_ms']['mean']:.2f}ms** wall-to-real-render; normal **{performance['frames']['normal']['mean']:.2f}FPS**, multi-floor **{performance['frames']['multi_floor']['mean']:.2f}FPS**, three actual windows per condition. Sequential HTTP after3warmups: normal mean **{performance['http']['navigation/route']['mean']:.2f}ms**, emergency mean **{performance['http']['emergency/route']['mean']:.2f}ms**,20samples each. Five sensor WS receipt intervals mean **{performance['sensor_ws_ms']['mean']:.2f}ms**. Raw data and full descriptive stats: `final-measurements.json`, `api-performance.json`, `final-performance-summary.json`. Existing reconnect check confirms current snapshot recovery. Historical4.40→9.59FPS remains a separate Stage8.3 result; fresh timing varies with contention/cache/thermal state. No population or load inference.

## 9. Basic security review

See SECURITY_REVIEW.md. Typed bounds, canonical IDs, assistant tool/action allowlists, token confirmations, session scoping, parameterized SQLite and transcript textContent were inspected. No arbitrary-code tool exists. Submission is assembled by explicit file allowlist with a manifest and high-confidence secret/forbidden-file scan. No databases, credentials, private keys, environment files, dependencies or generated models are included. The scan is not a professional audit or proof of absence of vulnerabilities. Production authentication/authorization remain absent; the interface selector is not a security boundary. Local servers bind loopback only.

## 10. Scientific preservation

All72 original scientific files match pre-refinement SHA-256 values; mismatches0. Baseline: `data/stage8_3/scientific-artifact-hashes.json`; release audit: `data/stage8_4/scientific-preservation.json` and `evidence-audit.json`. Curated charts are copies. Historical source hashes remain historical; release source manifest is separate.

## 11. Generated documentation

DEMO_SCRIPT.md (3/5/10minute versions and manual fallback), FINAL_HACKATHON_RESULTS.md, SYSTEM_ARCHITECTURE.md (six Mermaid diagrams), PROJECT_DESCRIPTION.md (approximately50/150/300words), PITCH_CONTENT.md (12slides, content only), JUDGES_QA.md (36questions), SECURITY_REVIEW.md, SOURCE_SUBMISSION_GUIDE.md, updated README.md and this report. Submission includes portable copies and indexes.

## 12. Curated screenshots

{shotpaths}

`submission/screenshots/INDEX.md` records source and interpretation. Actual application captures only. No video was created; screenshot/API/chart backup is complete. No final PowerPoint was created.

## 13. Curated charts

{chartpaths}

Each also has SVG. Chart index states sources, interpretations and limits. Original scientific files remain unchanged.

## 14. Submission package

`F:/CampusGuard-AI/submission/` contains portable documentation,16curated screenshots,11PNG/SVG chart pairs, selected reports/checks, actual redacted API examples, manifest and clean source-code.zip. `F:/CampusGuard-AI/CampusGuard-AI-submission.zip` is the local submission archive. The source archive includes canonical source/tests/config and all72scientific artifacts but no dependencies, runtime databases, caches or build outputs. No upload/submission to an external service occurred. See source guide and package-manifest.json for exact contents/hashes.

## 15. Remaining limits

No newly observed product defect remains open in the verified sequence. Known limits remain: slow software graphics; increased JS and engine advisory;13assistant task failures; synthetic distributions/one geometry; few independent disaster cases; no hardware sensors, real positioning, responder integration or production auth; no verified upper-floor accessible emergency path. No field safety, structural inspection, human evacuation benefit, scale or security certification is claimed. These are MVP limitations, not silently fixed by documentation.

## 16. Startup and presentation

```powershell
cd F:\\CampusGuard-AI
.\\scripts\\start_demo.ps1
.\\scripts\\check_demo.ps1
# stop only tracked demo processes
.\\scripts\\stop_demo.ps1
```

Final URL **http://127.0.0.1:5182**. Default start is offline once dependencies are installed, uses deterministic assistant and a fresh GUID DB. Alternate ports: `start_demo.ps1 -BackendPort 8022 -FrontendPort 5183`. Exact two-terminal manual fallback is in DEMO_SCRIPT.md. Recommended pitch:12slide content plus prohibited-edge, detection confusion, assistant tasks and rendering charts; show successful route, unavailable path and local assistance screenshots together. Work stops at Stage8.4.
''')
write('SOURCE_SUBMISSION_GUIDE.md',r'''
# Source submission and reproduction guide

The local `submission/source-code.zip` contains backend Python source/tests/evaluation datasets, frontend src/public/config/package+lockfile and Stage 8.4 verification scripts, requirements, project scripts, root Markdown documentation, all 72 original evaluation artifacts, historical rendering comparison evidence and release verification JSON/logs. It excludes node_modules, virtual environments, dist, caches, models, runtime databases, environment files, secrets and unrelated attachments. `submission/package-manifest.json` inventories the presentation package; `submission/source-manifest.json` inventories ZIP entries with SHA-256. No competition-specific file requirements are assumed.

Extract into a new directory before rebuilding. Install dependencies once while online:

```powershell
py -3.12 -m venv backend.venv
backend.venvScriptspython.exe -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
.scriptsstart_demo.ps1
```

Python3.12 and Node22 were used. Chrome/Edge with WebGL is enough for live use; browser automation additionally requires installed Chrome and project-local Playwright (already in the frontend lockfile). The startup scripts do not install anything, download models or require paid APIs. Source ZIP is not a portable dependency bundle; air-gapped installation requires pre-provisioned matching wheels/npm cache/dependencies. After installation, default application/demo requires no internet.

Regression from extracted root:

```powershell
cd backend
..venvScriptspython.exe -m unittest discover -s tests -v
..venvScriptspython.exe -m compileall -q assistant detection emergency navigation sensors evaluation main.py dashboard.py tests
cd ..rontend
npm run build
node verify-stage8-4.mjs
node verify-stage8-4-flows.mjs
node verify-stage8-4-isolation.mjs
node verify-stage8-4-confirmation.mjs
node verify-stage8-4-recovery.mjs
node verify-stage8-4-final-states.mjs
node rehearse-stage8-4.mjs
node measure-stage8-4.mjs final http://127.0.0.1:5182
cd ..
backend.venvScriptspython.exe scripts/measure_release_api.py
```

Browser scripts target default demo8021/5182, mutate only its isolated simulation and write new stage8.4 evidence. Run sequentially and stop/start afterwards for a clean live demo. These scripts assume project folders data/stage8_4, screenshots and submission/api-examples; create those directories if your source-only extraction omitted empty folders. `scripts/prepare_release_checks.py` is a maintainer helper that derives checks from full-workspace stage8.3 scripts; extracted releases already contain the generated stage8.4 checks and do not need that helper.

To reproduce the full scientific experiments, use a separate extracted source copy and run `backend.venvScriptspython.exe -m evaluation.run_all --mode full` from its backend folder after installation/build. Full mode writes evaluation_results and root evaluation reports; therefore do not run it over the preserved delivery if you want historical bytes unchanged. Compare a separate run to frozen files rather than treating timing changes as identical reproduction. No original scientific artifacts were regenerated for Stage8.4. Read EVALUATION_REPORT.md for seeds, repetitions, clocks, baselines and limits.

The presentation-only backup in submission/screenshots, charts, api-examples and Markdown needs no server or internet. No video or PowerPoint is included. To submit source elsewhere, use source-code.zip and the presentation package as required by the actual organizer; nothing was uploaded automatically.
''')
# Update root README by adding an early release entry while retaining all earlier documentation.
readme=(R/'README.md').read_text(encoding='utf-8')
marker='<!-- STAGE8_4_RELEASE -->'
if marker not in readme:
    block=r'''
<!-- STAGE8_4_RELEASE -->
## Stage 8.4 — final hackathon release

Use the reproducible production demo at **http://127.0.0.1:5182**:

```powershell
cd F:\CampusGuard-AI
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
# After the demo:
.\scripts\stop_demo.ps1
```

Scripts resolve their own project root, verify the project virtual environment/dependencies, build production assets, check ports/readiness and bind loopback only. Each start uses a new `data/demo/demo-<GUID>.sqlite3`; prior data and scientific results are retained. Only tracked PID/creation-time matches are stopped. Default assistant is deterministic and startup requires no internet after dependencies are installed. Ports can be set explicitly. No global software/model installation is automatic.

First-time setup: Python3.12, Node22; `py -3.12 -m venv backend\.venv`; `backend\.venv\Scripts\python.exe -m pip install -r requirements.txt`; from frontend run `npm ci`. Live use needs a WebGL browser; tests additionally use installed Chrome/Playwright. Exact manual startup and troubleshooting: [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

Features remain: interactive twin; ordinary/multi-floor/accessibility navigation;90virtual sensors; rules/Isolation Forest/risk/incidents; versioned hazard-aware evacuation; explicit no-route/local assistance; administrator monitoring; offline tool assistant; Simulation Lab and read-only science dashboard. Architecture: browser Three.js/shared stores ⇄ REST/WebSockets ⇄ FastAPI/NetworkX/detection/SQLite. See [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) and its six diagrams.

Release evidence: [STAGE8_4_REPORT.md](STAGE8_4_REPORT.md), [FINAL_HACKATHON_RESULTS.md](FINAL_HACKATHON_RESULTS.md), [security review](SECURITY_REVIEW.md), [source/reproduction guide](SOURCE_SUBMISSION_GUIDE.md). Presentation preparation: [12-slide content](PITCH_CONTENT.md), [project descriptions](PROJECT_DESCRIPTION.md), [judges’ Q&A](JUDGES_QA.md), [screenshots](submission/screenshots/INDEX.md), [charts](submission/charts/INDEX.md), [submission package](submission/README.md). No PowerPoint, generated functionality mockup, actual responder dispatch or external submission was created.

Final regression:133backend tests, Python compilation and production build pass. Run the test commands below with `backend/.venv/Scripts/python.exe`; Stage8.4 browser commands and exact data paths are in the source guide. Scientific reproduction writes files: run full evaluation in a separate extracted copy to retain all72historical hashes. Current limits include software-GPU slowness, larger JS payload/engine warning, bounded English failures, fictional sensors/geometry and no production authentication or certified emergency safety. Production needs surveyed accessible maps, physical validation, authenticated roles, TLS, institutional procedures and field/load evaluation.

'''
    readme=readme.replace('# CampusGuard AI\n','# CampusGuard AI\n\n'+block,1)
    (R/'README.md').write_text(readme,encoding='utf-8')
write('submission/README.md',r'''
# CampusGuard AI submission materials

Start with PROJECT_DESCRIPTION.md, then PITCH_CONTENT.md and DEMO_SCRIPT.md. Final verified numbers and failures are in FINAL_HACKATHON_RESULTS.md. SYSTEM_ARCHITECTURE.md contains six Mermaid diagrams; JUDGES_QA.md has36questions. This is a synthetic local hackathon MVP, not certified emergency guidance.

Contents:

- Seven requested content documents plus SECURITY_REVIEW.md and SOURCE_SUBMISSION_GUIDE.md.
- screenshots/:16real application captures and provenance index.
- charts/:11verified PNG/SVG pairs and scientific limitations index.
- api-examples/:redacted actual responses from continuous live rehearsal and assistant checks.
- reports/:original evaluation/performance reports, stage reports and release validation logs/JSON.
- source-code.zip:clean source plus frozen scientific evidence; source-manifest.json inventories it.
- package-manifest.json:SHA-256 inventory of every other package file.

Live startup from full/extracted project: scripts/start_demo.ps1, then http://127.0.0.1:5182. Stop via scripts/stop_demo.ps1. Read source guide for dependency installation and offline constraints. Presentation backup works without a server. No demonstration video or PowerPoint was created. No upload occurred. CampusGuard-AI-submission.zip in the project root packages this directory. Dependencies, virtual environments, caches, generated models, runtime DBs, secrets and unrelated attachments are excluded.

Raw scientific references in the content are relative to the extracted source root; all72original files are inside source-code.zip/evaluation_results. Package reports use original relative links, so inspect them in the extracted source tree for full image/data context. Plain numbers and curated visual indexes also work directly here.
''')
docs=['PROJECT_DESCRIPTION.md','SYSTEM_ARCHITECTURE.md','FINAL_HACKATHON_RESULTS.md','PITCH_CONTENT.md','DEMO_SCRIPT.md','JUDGES_QA.md','SECURITY_REVIEW.md','SOURCE_SUBMISSION_GUIDE.md']
for name in docs:shutil.copy2(R/name,S/name)
for p in R.glob('*REPORT.md'):shutil.copy2(p,S/'reports'/p.name)
shutil.copy2(R/'HACKATHON_RESULTS.md',S/'reports/HACKATHON_RESULTS.md')
for p in D.iterdir():
    if p.is_file() and p.suffix in {'.json','.log'}:shutil.copy2(p,S/'reports'/p.name)
for p in [R/'screenshots/stage8.4-browser-results.json',R/'screenshots/stage8.4-session-isolation-results.json',R/'screenshots/stage8.4-confirmation-results.json']:shutil.copy2(p,S/'reports'/p.name)
shutil.copy2(D/'assistant-examples.json',S/'api-examples/assistant.json')
write('submission/api-examples/README.md','''# Actual API responses

live-rehearsal.json contains actual requests/responses and a measured polled sensor-detection delay from the18-step rehearsal on isolated demo8021. assistant.json contains actual browser exchanges from the15-group assistant regression. Conversation identifiers and confirmation tokens are redacted; emergency session IDs identify synthetic records only. No fabricated responses are inserted. Source paths and timestamps remain evidence of the run, not current live state. No personal details were used; assistance messages are simulation defaults.
''')
# Allowlisted source files and selected evidence, no broad recursive workspace archive.
source=set(R.glob('*.md'))|{R/'requirements.txt',R/'.gitignore'}
for folder in ['backend','frontend/src','frontend/public','scripts']:
    source.update(p for p in (R/folder).rglob('*') if p.is_file() and p.suffix.lower() in {'.py','.ps1','.js','.css','.json','.svg','.sha256'} and not any(x in {'.venv','node_modules','__pycache__','artifacts'} for x in p.parts))
source.update(R/'frontend'/name for name in ['index.html','package.json','package-lock.json','vite.config.js'])
source.update((R/'frontend').glob('*stage8-4*.mjs'))
source.update(R/p for p in baseline)
source.update(p for p in (R/'data/stage8_3').iterdir() if p.name in {'comparison.json','before-measurements.json','after-measurements.json','rendering-comparison.png','rendering-comparison.svg','scientific-artifact-hashes.json'})
source.update(p for p in D.iterdir() if p.is_file() and p.suffix in {'.json','.log'} and p.name!='package-check.json')
manifest={p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source)}
(S/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(S/'source-code.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for p in sorted(source):archive.write(p,p.relative_to(R).as_posix())
# High-confidence secret and forbidden-content check; not a complete vulnerability audit.
files=[p for p in S.rglob('*') if p.is_file() and p.name!='package-manifest.json']
secret=re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}\b|\bsk-proj-[A-Za-z0-9_-]{30,}\b')
hits=[]
for p in files:
    if p.suffix!='.zip' and secret.search(p.read_bytes()):hits.append(str(p.relative_to(R)))
with zipfile.ZipFile(S/'source-code.zip') as archive:
    for name in archive.namelist():
        assert not any(x in name.split('/') for x in ['.venv','node_modules','__pycache__','dist'])
        assert not name.endswith(('.sqlite3','.db','.pem','.key','.env','.joblib','.pyc'))
        if secret.search(archive.read(name)):hits.append('source-code.zip/'+name)
assert not hits,hits
scan={'high_confidence_secret_hits':hits,'source_files':len(source),'package_files_before_manifest':len(files),'preserved_artifacts':len(baseline),'scientific_mismatches':bad,'limitations':'Pattern and allowlist review only; no professional security audit, dependency CVE scan or proof of absence of secrets.'}
(D/'package-check.json').write_text(json.dumps(scan,indent=2))
shutil.copy2(D/'package-check.json',S/'reports/package-check.json')
package={p.relative_to(S).as_posix():{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(S.rglob('*')) if p.is_file() and p.name!='package-manifest.json'}
(S/'package-manifest.json').write_text(json.dumps(package,indent=2))
with zipfile.ZipFile(R/'CampusGuard-AI-submission.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for p in sorted(S.rglob('*')):
        if p.is_file():archive.write(p,'submission/'+p.relative_to(S).as_posix())
print(json.dumps({'checks':checks,'source_files':len(source),'package_files':len(package),'scientific_files':len(baseline),'secret_hits':hits,'archive_bytes':(R/'CampusGuard-AI-submission.zip').stat().st_size},indent=2))
