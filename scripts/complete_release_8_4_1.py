"""Finalize local documentation and validate an allowlisted submission."""
from pathlib import Path
import json, shutil, hashlib, re, zipfile, os
import xml.etree.ElementTree as ET
from PIL import Image
R=Path(__file__).resolve().parents[1]; S=R/'submission'; D=R/'data/stage8_4_1'
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,t): p.write_text(t.strip()+'\n',encoding='utf-8')
limitations='All sensors are simulated; the building is fictional; evaluation uses synthetic scenarios. Real-world emergency safety is unestablished. Production authentication and authorization and real emergency-service integration are absent. Location is manually selected. Upper-floor accessible evacuation paths are not independently validated. Optional live Ollama integration was not exercised. Historical software-GPU rendering improved from 4.40 to 9.59 FPS; Stage 8.3 JavaScript increased from 735432 to 764318 bytes (+28886; 3.93%). No certification or hardware-GPU claim is made.'
commands=r'''```powershell
cd F:\CampusGuard-AI
.\scripts\start_demo.ps1
.\scripts\check_demo.ps1
# After the demonstration:
.\scripts\stop_demo.ps1
```'''
install=r'''```powershell
py -3.12 -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```'''
tests=r'''```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m compileall -q . ../scripts
cd ../frontend
npm run build
# With isolated demo running:
node verify-stage8-4.mjs
node rehearse-stage8-4.mjs
```'''
b=load(D/'browser-results.json'); d=load(D/'rehearsal-results.json'); a=load(D/'evidence-audit.json'); t=load(D/'backend-status.json')
assert t['tests']==t['compile']==0 and not b['errors'] and not d['errors']
assert a['preserved_artifacts']==72 and not a['hash_mismatches']
block='''<!-- FINAL_RELEASE_8_4_1 -->
## Final release — Stage 8.4.1

Release completion verified on 3 December 2026. See [final release report](STAGE8_4_REPORT.md) for fresh results and historical evidence boundaries.

'''+commands+'''

Application: **http://127.0.0.1:5182**; backend: http://127.0.0.1:8021. Scripts resolve their own root, build production assets, bind loopback and stop only tracked PID/creation-time matches. Dependencies must already be installed; default deterministic demonstration then works offline.

Reset: end emergency sessions, reset sensor simulation and emergency overrides in Simulation Lab, wait for recovery and resolve local assistance. Stop/start creates a completely fresh GUID database while retaining previous databases and all scientific evidence; reload the browser after restart. Reset is not database deletion.

Exact two-terminal manual startup fallback, controls and troubleshooting: [DEMO_SCRIPT.md](DEMO_SCRIPT.md#manual-startup-fallback). Stop manual servers with Ctrl+C in their own terminals. See [submission](submission/README.md), [scientific results](FINAL_HACKATHON_RESULTS.md) and [security review](SECURITY_REVIEW.md).

'''+limitations+'\n<!-- END_FINAL_RELEASE_8_4_1 -->\n'
p=R/'README.md'; text=p.read_text(encoding='utf-8'); text=re.sub(r'<!-- FINAL_RELEASE_8_4_1 -->.*?<!-- END_FINAL_RELEASE_8_4_1 -->\n?', '',text,flags=re.S); write(p,text.replace('# CampusGuard AI\n','# CampusGuard AI\n\n'+block,1))
write(R/'SOURCE_SUBMISSION_GUIDE.md','''# Source submission and reproduction

Extract submission/source-code.zip into a new directory. It contains source, tests, configuration, scripts, documentation and all 72 frozen scientific artifacts. No public source repository URL was supplied. Python 3.12, Node 22 and a WebGL browser were used. Browser tests additionally require installed Chrome and lockfile Playwright dependencies.

Install once while online, from the extracted root:

'''+install+'\n\nFrom that root use `.\\scripts\\start_demo.ps1`, `.\\scripts\\check_demo.ps1` and `.\\scripts\\stop_demo.ps1`. Open http://127.0.0.1:5182. Scripts resolve their own root. The archive excludes dependencies, runtime databases, generated models, caches and build outputs; it is not an offline dependency installer. Default demonstration works offline after installation.\n\nRegression:\n\n'+tests+'''

Run browser checks sequentially against an isolated demonstration. For scientific reproduction use a separate extracted copy: from backend run `.\\.venv\\Scripts\\python.exe -m evaluation.run_all --mode full`. This overwrites evaluation outputs, so never run it over frozen delivery evidence. Read EVALUATION_REPORT.md for methods. Plain raw-data paths in copied documents refer to this extracted source root. No external upload occurred.
''')
write(R/'STAGE8_4_REPORT.md',f'''# Stage 8.4 final release report — completion 8.4.1

## Executive summary and final project status

Remaining release preparation completed on 3 December 2026. Acceptance requires the accompanying integrity check to show zero errors. No redesign or major feature was introduced. Existing documentation, real screenshots, measured charts and actual API examples were reused.

## Completed functionality and release preparation

Fresh checks exercise Student Navigation, three-floor digital twin, normal multi-floor routes, offline campus assistant, Control Center, live sensors, sensor-based simulated fire detection, emergency routing, automatic rerouting, no-route behavior, local accessibility assistance, scientific evaluation and reset.

Fixed a genuine startup defect in scripts/demo_common.ps1: stale, exited or inaccessible process records without a readable StartTime return false rather than crashing ownership checks. Shutdown still requires matching PID and creation time.

## Fresh backend, compilation and production build

133 backend tests passed in 9.533 seconds. Python compilation exit 0. Sources: data/stage8_4_1/backend-tests.log, backend-status.json and compile.log. The first invocation from project root failed eight imports; the complete rerun from backend passed. Tests require that working directory.

Production build passed through startup: 41 modules; existing >500 kB chunk advisory remains. See frontend-build.log and build-assets.json for fresh emitted sizes. No warning threshold was raised.

## Fresh browser and demonstration verification

Browser: {len(b['checks'])} check groups, zero reported errors, including desktop/mobile, actual interaction, routing, telemetry and reconnection. Full continuous 18-step rehearsal: {len(d['checks'])} grouped checks, zero errors. Actual fire detection, route-version invalidation/alternate stair, both-stair no-route and assistance were observed, not fabricated. Sources: data/stage8_4_1/browser-results.json and rehearsal-results.json; actual responses in submission/api-examples/live-rehearsal.json.

Startup lifecycle passed duplicate-start refusal, occupied-port refusal without disturbing unrelated listener, tracked shutdown including worker, old database retention and restart from another directory into a fresh normal database. Sources: lifecycle-results.json, lifecycle.log, health.log and shutdown.log. Initial stale-process startup failure was fixed before successful lifecycle verification.

Fresh evidence is copied into submission/reports/fresh/. Prior data/stage8_4 checks are separately copied into reports/historical/. Not every historical supplementary assistant confirmation/isolation test was independently rerun in this completion stage.

## Scientific artifact preservation

Fresh audit verified all 72 original artifacts against the existing Stage 8.3 SHA-256 baseline: zero mismatches. CSV and JSON row values agree. No original experiment was regenerated. Sources: fresh/evidence-audit.json and reports/scientific-artifact-hashes.json.

## Verified scientific findings

Historical synthetic routing: 2070 requests per method; dynamic returns 1425 eligible routes and correctly withholds 645 with zero prohibited-edge traversals; shortest has 2240 and static 1200 prohibited traversals. Sample anomaly classification: 835 TP, 2352 TN, 48 FP and 5 FN; precision 0.9456, recall 0.9940, F1 0.9692. This differs from incident detection: nine designed incident onsets detected for each rules/hybrid evaluation. Assistant: 100/111 correct intents, 98/111 exact tasks; all 13 failures retained. Sources: EVALUATION_REPORT.md, FINAL_HACKATHON_RESULTS.md, evaluation_results/raw and summary.json in source archive.

## Performance measurements and boundaries

No new FPS, page-load or API latency benchmark was collected in 8.4.1. Historical Stage 8.4 software-renderer verification: normal 9.54 FPS, multi-floor 7.24 FPS, wall-to-render 2487 ms (three loads), normal HTTP 24.14 ms and emergency HTTP 77.61 ms (20 sequential samples each), five sensor intervals averaging 1427.15 ms. Source: reports/historical/final-performance-summary.json. Historical Stage 8.3 software-GPU improvement 4.40 to 9.59 FPS and JS increase 735432 to 764318 bytes are not hidden. Fresh build-assets.json records current bundle sizes, not a new rendering benchmark.

## Security review

Existing SECURITY_REVIEW.md records typed validation, fixed assistant tools, confirmations, scoped contexts and parameterized SQLite. Authentication/authorization remain absent. Final package integrity uses explicit source selection, forbidden-file checks and high-confidence secret/private-key pattern scanning, including source ZIP content. This is not a professional audit, vulnerability certification or proof of absence of all secrets. No external submission occurred.

## Startup, shutdown, reset and URL

{commands}

URL: **http://127.0.0.1:5182**. Exact manual fallback: DEMO_SCRIPT.md. Reset simulation/overrides, end sessions and resolve assistance; stop/start creates a fresh isolated database while retaining old history. Reload the browser after restart.

## Generated documentation and submission structure

Root README.md updated; STAGE8_4_REPORT.md and SOURCE_SUBMISSION_GUIDE.md created. Existing project description, architecture, final results, pitch, demo script, Q&A and security documentation copied into submission/.

submission/README.md indexes all documents. reports/ contains stage, evaluation, performance and security reports plus fresh/ and historical/ evidence. screenshots/INDEX.md indexes actual application PNGs. charts/INDEX.md indexes measured PNG/SVG pairs. api-examples/ contains actual responses. source-code.zip includes clean source and original scientific artifacts. source-manifest.json and package-manifest.json inventory files/hashes. Final wrapper: CampusGuard-AI-Hackathon-Submission.zip. No PowerPoint or video was created.

## Remaining limitations

{limitations}

## Release acceptance checklist

- [x] Final report, submission README and required document copies exist.
- [x] Reports populated; root README contains startup/shutdown/health/reset guidance and manual fallback link.
- [x] Fresh backend, compilation, build, lifecycle, critical browser and complete demo checks executed successfully.
- [x] All 72 scientific artifacts unchanged.
- [x] Package integrity, relative links, images, JSON, manifests and archive CRC checked; consult submission/integrity-check.json and data/stage8_4_1/package-result.json.
- [x] Historical measurements and limitations disclosed.

No remaining execution blocker observed. This does not establish real-world emergency suitability.
''')
for name in ['PROJECT_DESCRIPTION.md','SYSTEM_ARCHITECTURE.md','FINAL_HACKATHON_RESULTS.md','PITCH_CONTENT.md','DEMO_SCRIPT.md','JUDGES_QA.md','SECURITY_REVIEW.md','SOURCE_SUBMISSION_GUIDE.md']: shutil.copy2(R/name,S/name)
P=S/'reports'; P.mkdir(exist_ok=True)
for p in list(R.glob('*REPORT.md'))+[R/'SECURITY_REVIEW.md',R/'HACKATHON_RESULTS.md']: shutil.copy2(p,P/p.name)
for folder,dest in [(R/'data/stage8_4',P/'historical'),(D,P/'fresh')]:
 dest.mkdir(exist_ok=True)
 for p in folder.iterdir():
  if p.suffix in {'.json','.log'}: shutil.copy2(p,dest/p.name)
shutil.copy2(R/'data/stage8_3/scientific-artifact-hashes.json',P/'scientific-artifact-hashes.json')
write(S/'api-examples/README.md','''# Actual API responses

live-rehearsal.json contains actual synthetic isolated-demo responses from the fresh 18-step rehearsal. Browser-script session/confirmation fields are redacted. Values describe captured state, not live conditions. No responder was contacted.
''')
write(S/'README.md','''# CampusGuard AI submission

A fictional university digital twin combines navigation, simulated IoT detection and dynamic modeled evacuation. Hackathon track: not specified in supplied organizer materials; subject area is smart campus and safety simulation.

Capabilities: three-floor twin, multi-floor routes, live virtual sensors, hybrid detection, rerouting, no-route behavior, local accessibility assistance, offline assistant and scientific dashboard. Stack: Three.js, Vite, JavaScript, FastAPI, Python, NetworkX, scikit-learn, SQLite and WebSockets.

## Materials

- [Project description](PROJECT_DESCRIPTION.md)
- [Architecture](SYSTEM_ARCHITECTURE.md)
- [Scientific results](FINAL_HACKATHON_RESULTS.md)
- [Pitch](PITCH_CONTENT.md)
- [Demo script](DEMO_SCRIPT.md)
- [Judges Q&A](JUDGES_QA.md)
- [Security review](SECURITY_REVIEW.md)
- [Final report](reports/STAGE8_4_REPORT.md)
- [Evaluation](reports/EVALUATION_REPORT.md)
- [Performance](reports/PERFORMANCE_OPTIMIZATION_REPORT.md)
- [Screenshots](screenshots/INDEX.md), [charts](charts/INDEX.md), [API examples](api-examples/README.md)
- [Source guide](SOURCE_SUBMISSION_GUIDE.md), [source ZIP](source-code.zip)

reports/fresh/ contains newly executed checks; reports/historical/ earlier evidence. package-manifest.json lists package files, sizes and SHA-256; source-manifest.json inventories ZIP source entries. integrity-check.json records validation. Outer ZIP contains this directory. Raw-data paths in prose refer to extracted source, containing all 72 scientific artifacts.

## Installation, startup and testing

Extract source-code.zip into a new directory; no public repository URL was supplied. From extracted root install Python 3.12/Node 22 dependencies:

'''+install+'\n\nFrom extracted root run `.\\scripts\\start_demo.ps1`, then `.\\scripts\\check_demo.ps1`. Open **http://127.0.0.1:5182**. Stop with `.\\scripts\\stop_demo.ps1`. Default demo is offline after dependencies are installed. Each start uses a new database and preserves prior history. Follow the demo script for 3/5/10-minute sequences, reset and manual fallback.\n\n'+tests+'\n\nScientific reproduction instructions are in the source guide; use a separate extracted copy to preserve frozen evidence. Screenshots/charts/API examples provide an offline backup. No video or PowerPoint was created.\n\n## Limitations\n\n'+limitations)
source=set(R.glob('*.md'))|{R/'requirements.txt',R/'.gitignore'}
for folder in ['backend','frontend/src','frontend/public','scripts']:
 for p in (R/folder).rglob('*'):
  if p.is_file() and not any(x in {'.venv','node_modules','__pycache__','artifacts'} for x in p.relative_to(R).parts) and p.suffix.lower() in {'.py','.ps1','.js','.css','.json','.svg','.sha256'}: source.add(p)
source.update(R/'frontend'/name for name in ['index.html','package.json','package-lock.json','vite.config.js'])
source.update((R/'frontend').glob('*stage8-4*.mjs'))
source.update(R/p for p in load(R/'data/stage8_3/scientific-artifact-hashes.json'))
source.update(p for p in (R/'data/stage8_3').iterdir() if p.suffix in {'.json','.png','.svg'})
source.update(p for folder in [D,R/'data/stage8_4'] for p in folder.iterdir() if p.suffix in {'.json','.log'})
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
write(S/'source-manifest.json',json.dumps({p.relative_to(R).as_posix():digest(p) for p in sorted(source)},indent=2))
with zipfile.ZipFile(S/'source-code.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(source): z.write(p,p.relative_to(R).as_posix())
# Repair copied links to included targets; preserve missing source context as explicit plain paths.
for p in (R/'evaluation_results/charts').iterdir():
 if p.suffix in {'.png','.svg'} and not (S/'charts'/p.name).exists(): shutil.copy2(p,S/'charts'/p.name)
for p in S.rglob('*.md'):
 def fix(m):
  label,target=m.group(1),m.group(2)
  if re.match(r'\w+://|#|mailto:',target): return m.group(0)
  bare=target.split('#')[0]
  if (p.parent/bare).exists(): return m.group(0)
  for q in [S/bare,P/bare,S/'screenshots'/Path(bare).name,S/'charts'/Path(bare).name,P/Path(bare).name]:
   if q.exists(): return f'[{label}]({Path(os.path.relpath(q,p.parent)).as_posix()})'
  return f'{label} (`{target}` in extracted source)'
 write(p,re.sub(r'\[([^\]]+)\]\(([^)]+)\)',fix,p.read_text(encoding='utf-8')))
errors=[]; counts={'markdown_links':0,'images':0,'svg':0,'json':0}
secret=re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}\b|\bsk-proj-[A-Za-z0-9_-]{30,}\b')
def scan(name,b):
 if secret.search(b): errors.append('Secret pattern: '+name)
for p in S.rglob('*'):
 if not p.is_file(): continue
 rel=p.relative_to(S).as_posix(); data=p.read_bytes()
 if any(x in p.relative_to(S).parts for x in ['node_modules','.venv','__pycache__','dist']) or p.suffix.lower() in {'.db','.sqlite3','.pyc','.key','.pem'} or p.name.startswith('.env'): errors.append('Forbidden: '+rel)
 if p.suffix!='.zip': scan(rel,data)
 if p.suffix=='.json': load(p); counts['json']+=1
 if p.suffix=='.png':
  with Image.open(p) as im: im.verify()
  counts['images']+=1
 if p.suffix=='.svg': ET.parse(p); counts['svg']+=1
 if p.suffix=='.md':
  for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',data.decode('utf-8')):
   if re.match(r'\w+://|#|mailto:',target): continue
   counts['markdown_links']+=1
   if not (p.parent/target.split('#')[0]).exists(): errors.append('Broken link: '+rel+': '+target)
with zipfile.ZipFile(S/'source-code.zip') as z:
 assert z.testzip() is None
 for name in z.namelist():
  assert not any(x in name.split('/') for x in ['node_modules','.venv','__pycache__','dist'])
  assert not name.endswith(('.db','.sqlite3','.pyc','.key','.pem','.env','.joblib'))
  scan('source/'+name,z.read(name))
for name in ['screenshots','charts','reports','api-examples']: assert any((S/name).iterdir())
assert not errors,errors
write(S/'integrity-check.json',json.dumps({'errors':errors,'counts':counts,'scientific_artifacts':72,'hash_mismatches':[],'source_zip_crc':'passed','scope':'Allowlist and high-confidence secret/private-key scan, not professional audit.'},indent=2))
write(S/'package-manifest.json',json.dumps({p.relative_to(S).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(S.rglob('*')) if p.is_file() and p.name!='package-manifest.json'},indent=2))
archive=R/'CampusGuard-AI-Hackathon-Submission.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(S.rglob('*')):
  if p.is_file(): z.write(p,'submission/'+p.relative_to(S).as_posix())
with zipfile.ZipFile(archive) as z: assert z.testzip() is None
result={'archive':str(archive),'bytes':archive.stat().st_size,'crc':'passed','integrity_errors':errors,'counts':counts,'source_files':len(source)}
write(D/'package-result.json',json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
