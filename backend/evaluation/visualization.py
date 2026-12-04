import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from .metrics import classification
C=['#0072B2','#E69F00','#009E73','#CC79A7']
def generate(output):
 root=Path(output);charts=root/'charts';charts.mkdir(exist_ok=True);saved=[]
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'figure.facecolor':'white','axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
 def rows(n):
  p=root/'raw'/f'{n}.json';return json.loads(p.read_text()) if p.exists() else []
 def save(fig,n,title):
  fig.tight_layout();fig.savefig(charts/f'{n}.png',dpi=240,bbox_inches='tight');fig.savefig(charts/f'{n}.svg',bbox_inches='tight');plt.close(fig);saved.append(dict(name=n,title=title,url=f'/api/evaluation/charts/{n}.png'))
 def bars(n,title,labels,values,unit):
  if not values:return
  fig,ax=plt.subplots(figsize=(max(7,len(labels)*.55),4));ax.bar(labels,values,color=[C[i%4] for i in range(len(values))]);ax.set(title=title,ylabel=unit);ax.tick_params(axis='x',labelrotation=35)
  if min(values)>=0:ax.set_ylim(bottom=0)
  save(fig,n,title)
 def boxes(n,title,labels,values,unit):
  fig,ax=plt.subplots(figsize=(8,4));ax.boxplot(values,tick_labels=labels);ax.set(title=title,ylabel=unit);save(fig,n,title)
 r=rows('routing_results');methods=['shortest','static','dynamic']
 if r:
  bars('routing_comparison','Actual routing decisions',methods,[sum(x['eligible_route'] for x in r if x['method']==m) for m in methods],'Policy-eligible returned routes (count)')
  bars('prohibited_edges','Prohibited-edge traversals',methods,[sum(x['prohibited'] for x in r if x['method']==m) for m in methods],'Violating traversals (count)')
  bars('route_availability','Modeled eligible route availability',methods,[100*np.mean([x['eligible_route'] for x in r if x['method']==m]) for m in methods],'Eligible routes / requests (%)')
  boxes('route_latency','Routing calculation latency',methods,[[x['calculation_ms'] for x in r if x['method']==m and x['calculation_ms'] is not None] for m in methods],'Algorithm/service call time (ms)')
 r=rows('dynamic_rerouting_results')
 if r:boxes('dynamic_latency','Dynamic session broadcasts',['Invalidation','Any update','New route'],[[x[k] for x in r if x[k] is not None] for k in ('invalidation_ms','update_ms','new_route_ms')],'From restriction installed to broadcast (ms)')
 r=rows('matched_distances')
 if r:bars('matched_distance','Matched eligible routes only',methods[:2],[np.mean([x['difference_m'] for x in r if x['baseline']==m]) for m in methods[:2]],'Mean dynamic minus baseline distance (m)')
 r=rows('detection_results')
 if r:
  metrics=[];fig,axes=plt.subplots(1,2,figsize=(9,4))
  for ax,g in zip(axes,['environment','vibration']):
   a=[x for x in r if x['group']==g];s=classification([x['label'] for x in a],[x['prediction'] for x in a]);metrics.append(s);matrix=np.array(s['confusion_matrix']);ax.imshow(matrix,cmap='Blues');ax.set(xticks=[0,1],yticks=[0,1],xticklabels=['Normal','Outlier'],yticklabels=['Normal','Outlier'],xlabel='Predicted',ylabel='Truth',title=g.title())
   for (i,j),v in np.ndenumerate(matrix):ax.text(j,i,str(v),ha='center',va='center',color='white' if v>matrix.max()/2 else 'black')
  save(fig,'detection_confusion','Synthetic sample confusion matrices')
  fig,ax=plt.subplots(figsize=(7,4));xx=np.arange(2)
  for i,k in enumerate(['precision','recall','f1']):ax.bar(xx+(i-1)*.23,[m[k] or 0 for m in metrics],width=.23,label=k,color=C[i])
  ax.set(xticks=xx,xticklabels=['Environment','Vibration'],ylim=(0,1.05),ylabel='Synthetic sample metric',title='Isolation Forest outlier detection');ax.legend();save(fig,'detection_metrics','Synthetic outlier metrics')
 r=rows('detection_sequences')
 if r:
  kinds=sorted({x['scenario'] for x in r if x['method']=='hybrid' and x['detection_delay_seconds'] is not None})
  if kinds:bars('detection_delay','Detected incident delay (misses reported separately)',kinds,[np.mean([x['detection_delay_seconds'] for x in r if x['scenario']==k and x['method']=='hybrid' and x['detection_delay_seconds'] is not None]) for k in kinds],'Synthetic seconds from onset')
  bars('normal_alerts','Normal-sequence disaster alerts',['rules','hybrid'],[sum(x['disaster_alerts'] for x in r if x['scenario']=='normal' and x['method']==m) for m in ['rules','hybrid']],'Created fire/shaking incidents (count)')
 r=rows('assistant_results')
 if r:
  cats=sorted({x['category'] for x in r})
  for name,key,title in [('assistant_intents','intent_correct','Offline assistant intent accuracy'),('assistant_tasks','success','Exact assistant task success')]:bars(name,title,cats,[100*np.mean([x[key] for x in r if x['category']==c]) for c in cats],'Correct / category requests (%)')
  fig,ax=plt.subplots(figsize=(7,4));ax.hist([x['response_ms'] for x in r],bins=20,color=C[0]);ax.set(xlabel='Service response time (ms)',ylabel='Requests',title='Offline assistant response latency');save(fig,'assistant_latency','Assistant response latency')
 r=rows('performance_results')
 if r:
  names=sorted({x['endpoint'] for x in r});boxes('api_performance','Sequential one-client loopback HTTP',names,[[x['latency_ms'] for x in r if x['endpoint']==n] for n in names],'HTTP round trip (ms)')
 r=[x for x in rows('websocket_results') if x.get('latency_ms') is not None]
 if r:bars('websocket_latency','Observed WebSocket events (n = 1 per event)',[{'route_invalidated':'Route invalidation','route_update':'Route update','reconnect_snapshot':'Reconnect snapshot','incident_delivery_from_scenario_start':'Scenario to incident','incident_reading_timestamp_to_receive':'Reading to incident'}.get(x['kind'],x['kind']) for x in r],[x['latency_ms'] for x in r],'Elapsed time (ms); start/end definitions in report')
 r=[x for x in rows('frontend_performance') if x.get('rendered_fps') is not None]
 if r:bars('frontend_rendering','Headless Chrome / software GPU rendering',[x['scenario'] for x in r],[x['rendered_fps'] for x in r],'Actual WebGL render calls per second')
 (charts/'index.json').write_text(json.dumps(saved,indent=2),encoding='utf-8');return saved
