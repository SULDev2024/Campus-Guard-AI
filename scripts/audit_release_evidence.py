"""Read-only cross-checks of frozen CSV/JSON experimental evidence."""
from pathlib import Path
import json,csv,hashlib,statistics
R=Path(__file__).resolve().parents[1]; O=R/'data/stage8_4'
def load(name):return json.loads((R/'evaluation_results/raw'/f'{name}.json').read_text())
summary=json.loads((R/'evaluation_results/summary.json').read_text())
checks=[]
for name in ['routing_results','detection_results','detection_sequences','assistant_results','dynamic_rerouting_results','performance_results','websocket_results','frontend_performance']:
    rows=load(name)
    with (R/'evaluation_results/raw'/f'{name}.csv').open(newline='',encoding='utf-8') as f: cr=list(csv.DictReader(f))
    assert len(rows)==len(cr),(name,len(rows),len(cr))
    # Heterogeneous event rows use the union of keys in CSV, with empty cells for absent JSON fields.
    union=set().union(*(set(r) for r in rows))
    assert union==set(cr[0]) if rows else True
    for jr,cv in zip(rows,cr):
        for key,value in jr.items():
            encoded=json.dumps(value) if isinstance(value,(list,dict)) else str(value) if value is not None else ''
            assert cv[key]==encoded or isinstance(value,bool) and cv[key].lower()==str(value).lower(),(name,key,cv[key],encoded)
    checks.append({'file':name,'json_rows':len(rows),'csv_rows':len(cr),'all_values_match':True})
route=load('routing_results'); methods={}
for method in ['shortest','static','dynamic']:
    rows=[r for r in route if r['method']==method]
    actual={'requests':len(rows),'available':sum(r['route_available'] for r in rows),'eligible':sum(r['eligible_route'] for r in rows),'correct_unavailable':sum(r['correct_unavailable'] for r in rows),'prohibited_edges':sum(r['prohibited'] for r in rows),'stale_routes':sum(r['stale_route'] for r in rows)}
    for k,v in actual.items():assert summary['routing']['methods'][method][k]==v,(method,k)
    methods[method]=actual
d=load('detection_results');counts={k:sum(test(r) for r in d) for k,test in {'tp':lambda r:r['label']==1 and r['prediction']==1,'tn':lambda r:r['label']==0 and r['prediction']==0,'fp':lambda r:r['label']==0 and r['prediction']==1,'fn':lambda r:r['label']==1 and r['prediction']==0}.items()}
for k,v in counts.items():assert summary['detection']['combined'][k]==v
precision=counts['tp']/(counts['tp']+counts['fp']);recall=counts['tp']/(counts['tp']+counts['fn'])
assert abs(summary['detection']['combined']['precision']-precision)<1e-12
assert abs(summary['detection']['combined']['recall']-recall)<1e-12
assert abs(summary['detection']['combined']['f1']-2*precision*recall/(precision+recall))<1e-12
assert abs(summary['detection']['combined']['false_positive_rate']-counts['fp']/(counts['fp']+counts['tn']))<1e-12
print('Assistant raw fields:',list(load('assistant_results')[0]));print('Sequence fields:',list(load('detection_sequences')[0]));print('Dynamic fields:',list(load('dynamic_rerouting_results')[0]));print('Performance fields:',list(load('performance_results')[0]))
ar=load('assistant_results')
assert sum(r['intent_correct'] for r in ar)==100
assert sum(r['success'] for r in ar)==98
assert [r['id'] for r in ar if not r['success']]==summary['assistant']['failures']
assert abs(statistics.mean(r['response_ms'] for r in ar)-summary['assistant']['response_ms']['mean'])<1e-8
for method in ['rules','hybrid']:
    rows=[r for r in load('detection_sequences') if r['method']==method]
    assert len(rows)==36 and sum(r['expected_incidents'] for r in rows)==9 and sum(r['detected_incidents'] for r in rows)==9
    assert sum(r['false_disaster_alerts'] for r in rows)==0
    delays=[r['detection_delay_seconds'] for r in rows if r['detection_delay_seconds'] is not None]
    assert abs(statistics.mean(delays)-summary['detection']['incident_methods'][method]['delay_seconds']['mean'])<1e-8
dr=load('dynamic_rerouting_results')
assert len(dr)==10 and sum(r['automatic_reroute'] for r in dr)==5 and all(r['ordered_invalidation'] for r in dr)
assert abs(statistics.mean(r['invalidation_ms'] for r in dr)-summary['dynamic']['invalidation_ms']['mean'])<1e-8
assert abs(statistics.mean(r['new_route_ms'] for r in dr if r['new_route_ms'] is not None)-summary['dynamic']['new_route_ms']['mean'])<1e-8
performance=load('performance_results')
for endpoint,stats in summary['performance']['api'].items():
    rows=[r for r in performance if r['endpoint']==endpoint]
    assert len(rows)==stats['n']
    assert abs(statistics.mean(r['latency_ms'] for r in rows)-stats['mean'])<1e-8
baseline=json.loads((R/'data/stage8_3/scientific-artifact-hashes.json').read_text())
bad=[p for p,h in baseline.items() if hashlib.sha256((R/p).read_bytes()).hexdigest()!=h];assert not bad
result={'checks':checks,'routing':methods,'sample_detection':counts,'preserved_artifacts':len(baseline),'hash_mismatches':bad}
(O/'evidence-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
