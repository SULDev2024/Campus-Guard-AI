from pathlib import Path
import json,shutil,hashlib,statistics,re,zipfile
R=Path(__file__).resolve().parents[1]; S=R/'submission'; D=R/'data/stage8_4'
def read(path):return json.loads((R/path).read_text(encoding='utf-8-sig'))
def write(path,text):(R/path).write_text(text.strip()+'\n',encoding='utf-8')
summary=read('evaluation_results/summary.json'); comparison=read('data/stage8_3/comparison.json')
measure=read('data/stage8_4/final-measurements.json'); api=read('data/stage8_4/api-performance.json')
def stats(values):
    values=sorted(values); n=len(values); p=(n-1)*.95; i=int(p)
    return {'n':n,'mean':statistics.mean(values),'median':statistics.median(values),'sd':statistics.stdev(values) if n>1 else None,'p95':values[i]+(values[min(i+1,n-1)]-values[i])*(p-i),'min':min(values),'max':max(values)}
final={'loads_ms':stats([x['wall_to_building_ms'] for x in measure['loads']]),'frames':{k:stats([x['rendered_fps'] for x in measure['frames'] if x['scenario']==k]) for k in sorted(set(x['scenario'] for x in measure['frames']))},'total_js':sum(x['bytes'] for x in measure['bundle']),'total_gzip':sum(x['gzip_bytes'] for x in measure['bundle']),'initial_js':sum(x['bytes'] for x in measure['initial_js']),'largest_js':max(x['bytes'] for x in measure['bundle']),'http':{k:stats([x['latency_ms'] for x in api['http_samples'] if x['endpoint']==k]) for k in sorted(set(x['endpoint'] for x in api['http_samples']))},'sensor_ws_ms':stats([x['interval_ms'] for x in api['sensor_ws']])}
(D/'final-performance-summary.json').write_text(json.dumps(final,indent=2))
rows=[]
for name,label in [('shortest','Hazard-blind shortest'),('static','Static initial policy'),('dynamic','Dynamic current policy')]:
    m=summary['routing']['methods'][name];rows.append(f'| {label} | {m["requests"]} | {m["available"]} | {m["eligible"]} | {m["correct_unavailable"]} | {m["prohibited_edges"]} | {m["stale_routes"]} |')
metrics=[
('Prohibited traversals','shortest 2240; static 1200','dynamic 0','Current restrictions enforced','Repeated fictional snapshots','evaluation_results/raw/routing_results.csv'),
('Eligible route / all requests','shortest 1125/2070; static 1305/2070','1425/2070; 645 correct withheld','Explicit no-route can be correct','Returned ≠ eligible; includes accessibility strata','evaluation_results/raw/routing_results.json'),
('Invalidation / replacement','retained baselines do not refresh','16.28 ms mean invalidation n=10; 39.66 ms new path n=5','10/10 invalidation-before-update','Service + SQLite, not browser/network delay','evaluation_results/raw/dynamic_rerouting_results.csv'),
('Synthetic anomaly precision / recall / F1','No equivalent classifier baseline','0.9456 / 0.9940 / 0.9692','835 TP, 2352 TN, 48 FP, 5 FN','3240 constructed outlier vectors, not disasters','evaluation_results/raw/detection_results.csv'),
('Synthetic anomaly FPR','—','48/(2352+48) = 0.0200','2% sampled normal vectors flagged','Not real-world incident false-alarm rate','evaluation_results/raw/detection_results.json'),
('Incident detection','rules 9/9','hybrid 9/9; zero false disaster incidents','No hybrid incident-accuracy advantage shown','36 sequences per method, nine designed onsets','evaluation_results/raw/detection_sequences.csv'),
('Incident delay','rules fire 1 s; shaking 2 s','hybrid fire 1 s; shaking 2 s','Same synthetic incident delays','Patched one-second evaluation clock; live ramp differs','evaluation_results/raw/detection_sequences.json'),
('Assistant intent / exact task','—','100/111 (90.09%) / 98/111 (88.29%)','Bounded offline tool assistant','13 failed tasks; manually authored English set','evaluation_results/raw/assistant_results.csv'),
('Assistant service latency','—','mean 2.90 ms; P95 11.53 ms; n=111','Direct service calls','Separate from HTTP/browser interaction','evaluation_results/raw/assistant_results.json'),
('Historical HTTP emergency / assistant','—','75.35 / 9.17 ms mean, n=20 each','Sequential loopback requests','No load/scalability estimate; emergency max625.77 ms','evaluation_results/raw/performance_results.csv'),
('Stage 8.3 normal FPS','4.4023','9.5859','Delivered rendering changes','SwiftShader, n=3; no hardware GPU inference','data/stage8_3/comparison.json'),
('Stage 8.3 total JS bytes','735432','764318','28886 more bytes','Main engine >500 kB advisory remains','data/stage8_3/comparison.json'),
('Final backend regression','133 existing tests','133 passed','Full suite rerun in project venv','Not a proof of all safety/security properties','data/stage8_4/backend-tests.log'),
]
table='| Metric | Baseline | CampusGuard AI | Interpretation | Limitation | Supporting source |\n|---|---|---|---|---|---|\n'+'\n'.join('| '+' | '.join(row)+' |' for row in metrics)
text='''# Final hackathon results — verified evidence

Stage 8.4 cross-checks the preserved Stage 8.2 CSV/JSON against the saved summaries; it does not rerun or overwrite those experiments. `data/stage8_4/evidence-audit.json` records row/value checks and recomputed routing, confusion, assistant and incident counts. All 72 original artifacts have unchanged SHA-256 hashes. Historical Stage 5 values are not used as current headline results.

## Compact evidence table

'''+table+'''

## Routing definitions and denominators

A is distance-optimal Dijkstra with ordinary elevators removed, the same mobility/source/exits, enabled/blocked flags honored, but no changing hazard evidence. B is the actual initial emergency policy retained as a static route. C is current EmergencyService routing. The primary hazard fixture disables occupancy congestion for controlled comparison; separately labeled congestion cases use the same modeled load for B/C. Accessibility cases share step-free policies. A/B retention is the experimental definition, not an inferior Dijkstra implementation.

There are 19 scenario families, 324 source/scenario pairs and 6210 method/snapshot records (2070 each). Repetitions are not independent disasters. Prohibited counts are edge traversals, not people or incidents. The independent policy oracle checks permitted connectivity, pauses, accessibility and hard exclusions. C has no false-unavailable outcome in these tested cases.

| Method | Requests | Returned | Eligible | Correct withheld | Prohibited traversals | Stale |
|---|---|---|---|---|---|---|
'''+ '\n'.join(rows)+'''

Matched eligible paths do not show an overall distance reduction: dynamic minus shortest mean +0.4804 m (n=1125), median 0; dynamic minus static +0.0004 m (n=1305), median 0, with rounding effects. Dynamic initial computation mean4.8465 ms versus shortest1.0381/static1.3354 ms; recalculation4.2873 ms (n=450). More computation buys current policy processing, not measured faster evacuation. Sources: `evaluation_results/raw/matched_distances.csv`, `routing_results.csv`, `summary.json`; full methodology `EVALUATION_REPORT.md`.

## Detection and assistant interpretation

Environmental model: 415TP/1168TN/32FP/5FN; vibration:420TP/1184TN/16FP/0FN. Pooled outlier classification is separate from incident creation. Training normal vectors and evaluation RNGs are disjoint but drawn from related synthetic distributions. Rules and hybrid replay the same 36 seeded temporal sequences; nine constructed fire/shaking/recovery onsets are detected by both. Zero observed false disaster incidents does not imply a zero population false-positive rate. Mean incident recovery is four synthetic seconds. Sources: `evaluation_results/raw/detection_results.json`, `detection_sequences.json`, `detection_observations.csv`.

Assistant failures are all thirteen IDs in `evaluation_results/raw/assistant_failures.json`: 009,010,017,018,030,046,052,062,063,076,090,095,097 (prefix assistant-). They include room/floor paraphrases, CO2/occupancy wording, ambiguity and unsupported-operation classification. The conservative guidance probe passed3/4: an explicit normal request could still use the ordinary elevator during stair closure; normal and emergency modes are separate. Three emergency-policy probes withheld unavailable evacuation guidance. Confirmation/isolation checks passed; this is not unrestricted language understanding or general authentication. No verified LLM/Ollama result exists. Source: `assistant_policy.json`, `assistant_results.json`, `EVALUATION_REPORT.md`.

## Rendering optimization and fresh release check

Historical Stage 8.3: (9.5859−4.4023)/4.4023×100 ≈117.75% mean normal FPS increase, using unrounded values in `comparison.json`; total JS increase (764318−735432)/735432×100 ≈3.93%. These are delivered application measurements with different materials/shadow quality/framing, not an isolated renderer experiment. The initial payload also rose707799→722813 bytes. The engine chunk remains595858 bytes and triggers the advisory. See PERFORMANCE_OPTIMIZATION_REPORT.md.

'''
text+=f'Fresh Stage 8.4 production verification: normal FPS {final["frames"]["normal"]["mean"]:.2f}, multi-floor {final["frames"]["multi_floor"]["mean"]:.2f}; wall-to-render mean {final["loads_ms"]["mean"]:.2f} ms across three navigations; total JS {final["total_js"]} bytes. Normal HTTP mean {final["http"]["navigation/route"]["mean"]:.2f} ms and emergency HTTP mean {final["http"]["emergency/route"]["mean"]:.2f} ms, 20 sequential calls each after three warm-ups. Sensor receipt interval mean {final["sensor_ws_ms"]["mean"]:.2f} ms over five intervals. These are a separate verification run, not a controlled new optimization comparison. Raw: `data/stage8_4/final-measurements.json`, `api-performance.json`, descriptive statistics `final-performance-summary.json`.\n\n'
text+='''## Limitations and recommended visuals

One fictional building, three seeds, nine constructed disaster onsets, small designed convenience samples, manually authored English data, single-machine loopback, software GPU and evolving CPU/thermal/cache/telemetry state. No inferential significance, field safety, human evacuation-time benefit, hardware GPU performance or scale conclusion. Authentication, real positioning, physical sensors, actual responders and certified emergency deployment are absent. Slowness, failures and no-route outcomes are part of the evidence.

Use submission/charts/{routing_comparison,prohibited_edges,dynamic_latency,detection_confusion,detection_metrics,assistant_tasks,api_performance,rendering-comparison}.png. Each has an index with source, interpretation and limits. Show the actual no-route and assistance screenshots alongside successful routing. Sources use project-root-relative paths; source-code.zip includes all 72 frozen experimental files for offline inspection.
'''
write('FINAL_HACKATHON_RESULTS.md',text)
# Curate stage 8.4 real browser captures, favor the continuous rehearsal where available.
shots={'student-desktop':'Student Navigation and three-floor model','student-mobile':'Mobile navigation sheet and actual route','control-center':'Administrator overview with current simulation data','digital-twin':'Exploded three-floor architectural twin','multifloor-navigation':'Actual Room 101 to Room 306 assistant route','sensor-monitoring':'Live virtual sensor table','fire-detection':'Sensor-detected potential-fire incident','hazard-visualization':'Actual detected-fire Hazard View overlay','emergency-evacuation':'Room 306 standard emergency route','dynamic-rerouting':'Alternative after closing the reported used staircase','no-route':'Both stairs closed, explicit unavailable state and no green geometry','accessibility-assistance':'Upper-floor step-free limitation and local request','assistance-center':'Actual local request in administrator table','campus-assistant':'Offline assistant interface','scientific-evaluation':'Preserved Stage 8.2 evaluation dashboard','simulation-lab':'Actual scenario and labeled override controls'}
index=['# Curated real application screenshots','All captures are from the working local application, not generated mockups. Synthetic/demo status remains visible. Paths below are relative to this directory.']
for name,description in shots.items():
    options=[R/f'screenshots/stage8.4-demo-{name}.png',R/f'screenshots/stage8.4-{name}.png',R/f'screenshots/stage8.3-{name}.png']
    source=next(p for p in options if p.exists());shutil.copy2(source,S/'screenshots'/f'{name}.png');index.append(f'- [{name}.png]({name}.png): {description}. Source: `{source.relative_to(R).as_posix()}`. Saved demonstration, not a live view or real emergency.')
write('submission/screenshots/INDEX.md','\n\n'.join(index))
charts={'routing_comparison':('Actual routing decisions','Repeated fictional snapshots; returned paths may violate policy'),'prohibited_edges':('Prohibited-edge traversals','Traversal counts, not separate disasters'),'dynamic_latency':('Session invalidation/update timing','Service + persistence, not network latency'),'detection_confusion':('Synthetic outlier confusion matrices','Sample-level vectors, not incident classifier'),'detection_metrics':('Outlier precision recall F1','Related synthetic distributions, no field validation'),'detection_delay':('Constructed incident delays','Nine designed onsets, accelerated evaluation clock'),'assistant_tasks':('Exact offline assistant tasks','111 implementer-authored English requests,13 failures'),'assistant_intents':('Assistant intent recognition','Bounded patterns, not unrestricted language'),'api_performance':('Sequential loopback HTTP','20 samples per endpoint,no concurrency test'),'websocket_latency':('Observed WebSocket events','Individual event n=1,not distributions')}
index=['# Verified chart index','PNG/SVG files are unchanged copies. All Stage 8.2 values remain historical; see FINAL_HACKATHON_RESULTS.md and EVALUATION_REPORT.md.']
for name,(title,limit) in charts.items():
    for ext in ['png','svg']:shutil.copy2(R/f'evaluation_results/charts/{name}.{ext}',S/f'charts/{name}.{ext}')
    index.append(f'- [{title}]({name}.png) ([SVG]({name}.svg)). Source: `evaluation_results/charts/{name}.png/.svg`; raw: `evaluation_results/raw/` corresponding category. Interpretation: {title.lower()} from the preserved measurements. Limitation: {limit}.')
for ext in ['png','svg']:shutil.copy2(R/f'data/stage8_3/rendering-comparison.{ext}',S/f'charts/rendering-comparison.{ext}')
index.append('- [Rendering optimization](rendering-comparison.png) ([SVG](rendering-comparison.svg)). Source: `data/stage8_3/rendering-comparison.png/.svg`, raw `before-measurements.json`, `after-measurements.json`, `comparison.json`. Interpretation: delivered Stage 8.3 software-rendering change. Limitation: three windows, changed rendering quality/framing, single SwiftShader machine; payload increased.')
write('submission/charts/INDEX.md','\n\n'.join(index))
# Correct UI wording in the prepared script without altering the app.
p=R/'DEMO_SCRIPT.md';t=p.read_text(encoding='utf-8').replace('Start fire simulation','Simulate fire').replace('mark unavailable and apply','click Administrator override: close selected element');p.write_text(t,encoding='utf-8')
print(json.dumps(final,indent=2))
