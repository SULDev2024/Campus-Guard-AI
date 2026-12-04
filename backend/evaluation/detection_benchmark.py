"""Independent synthetic sample-level and time-sequence evaluations."""
import asyncio
from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from dataclasses import replace
import numpy as np
from .metrics import classification,statistics,save_rows
from .fixture import Fixture
from detection.anomaly_model import IsolationForestModels
from detection.config import DetectionConfig
from detection.service import DetectionService
from detection.storage import DetectionStorage
from detection.models import RISK_ORDER

KINDS=('normal','occupancy','smoke_fluctuation','gradual','fire','shaking','isolated_vibration','temperature_spike','sensor_failure','missing','stale','recovery')

def sample_data(seed,models):
    rng=np.random.default_rng(seed);env,vib=models._synthetic_normal(seed+1,400)
    fire=np.column_stack([rng.uniform(35,105,80),rng.uniform(1.3,4.5,80),rng.uniform(12,90,80),rng.uniform(1.5,5,80),rng.uniform(450,1800,80),rng.uniform(28,90,80),rng.uniform(10,80,80)])
    gradual=np.column_stack([rng.uniform(28,38,60),rng.uniform(.05,.4,60),rng.uniform(2,7,60),rng.uniform(-.1,.4,60),rng.uniform(700,1600,60),rng.uniform(25,34,60),rng.uniform(2,6,60)])
    shaking=np.column_stack([rng.uniform(.08,.45,80),rng.uniform(.14,.55,80),rng.uniform(.04,.18,80),rng.uniform(.6,1,80),rng.uniform(.6,1,80)])
    isolated=np.column_stack([rng.uniform(.005,.02,60),rng.uniform(.08,.5,60),rng.uniform(.02,.15,60),rng.uniform(0,.2,60),rng.uniform(0,.16,60)])
    return {'environment':(np.vstack([env,fire,gradual]),[0]*400+[1]*140,['normal']*400+['fire_pattern']*80+['gradual_outlier']*60),'vibration':(np.vstack([vib,shaking,isolated]),[0]*400+[1]*140,['normal']*400+['coordinated']*80+['isolated']*60)}

def sequence(f,kind,seconds,seed):
    rng=np.random.default_rng(seed);epoch=datetime(2026,1,1,tzinfo=timezone.utc);output=[]
    for tick in range(seconds):
      clock=epoch+timedelta(seconds=tick);readings=f.engine.step()
      active=10<=tick<30
      for r in readings:
        r['timestamp']=clock.isoformat();r['status']='online'
        t=r['type'];target=r['associatedElementId']=='room-203'
        # Fixed independent telemetry sequence; labels never enter predictor fields.
        if t=='temperature':r['currentReading']=23.+float(rng.normal(0,.06))
        if t=='smoke':r['currentReading']=2.3+float(rng.normal(0,.04))
        if t=='air_quality':r['currentReading']=650.+float(rng.normal(0,5))
        if t=='vibration':r['currentReading']=.0055+float(rng.normal(0,.0002))
        if t=='occupancy':r['currentReading']=int(rng.integers(0,18))
        if kind=='smoke_fluctuation' and t=='smoke':r['currentReading']=max(0,2.3+np.sin(tick/8))
        if kind=='gradual' and target and t=='temperature':r['currentReading']=23+tick*.055
        if active and kind in {'fire','recovery'} and target and t in {'temperature','smoke'}:r['currentReading']=(35+(tick-10)*2.5) if t=='temperature' else (14+(tick-10)*2)
        if active and kind=='shaking' and t=='vibration':r['currentReading']=.3
        if active and kind=='isolated_vibration' and r['sensorId']=='sensor-vibration-floor-2-1':r['currentReading']=.3
        if tick==15 and kind=='temperature_spike' and target and t=='temperature':r['currentReading']=85.
        if active and target and t=='smoke':
          if kind=='sensor_failure':r.update(currentReading=None,status='offline')
          if kind=='missing':r['currentReading']=None
          if kind=='stale':r['timestamp']=(clock-timedelta(seconds=15)).isoformat()
      output.append((clock,[{k:r.get(k) for k in ('sensorId','type','associatedElementId','roomId','floorId','timestamp','status','currentReading')} for r in readings]))
    return output

def clock_class(clock):
    class Clock(datetime):
        @classmethod
        def now(cls,tz=None):return clock
    return Clock

def batch_cache(model,keys):
    cache={}
    for group in ('environment','vibration'):
      vectors=sorted({v for g,v in keys if g==group})
      if not vectors:continue
      pipeline=model.models[group];data=np.asarray(vectors);pred=pipeline.predict(data);scores=-pipeline.decision_function(data)
      for v,p,s in zip(vectors,pred,scores):cache[(group,v)]={'isAnomaly':bool(p==-1),'anomalyScore':round(float(s),5),'featureGroup':group,'scoreMeaning':'uncalibrated Isolation Forest outlier score; not a probability'}
    return cache

async def run(config):
    samples=[];incidents=[];observations=[];model=IsolationForestModels(DetectionConfig());model.train()
    for seed in config.seeds:
      if seed in {41,42,43}:raise ValueError('Evaluation seed overlaps model training seeds')
      for group,(x,y,kinds) in sample_data(seed,model).items():
        prediction=model.models[group].predict(x);scores=-model.models[group].decision_function(x)
        for i,(truth,p,score,kind,vector) in enumerate(zip(y,prediction,scores,kinds,x)):
          samples.append(dict(experiment_id=f'{seed}:{group}:{i}',seed=seed,group=group,kind=kind,label=truth,prediction=int(p==-1),score=float(score),features=vector.tolist()))
    with TemporaryDirectory(dir=Path(config.output)/'raw') as directory:
      for seed in config.seeds:
       for kind in KINDS:
        f=Fixture(directory,seed);seconds=config.normal_seconds if kind=='normal' else config.sequence_seconds
        seq=sequence(f,kind,seconds,seed*100+KINDS.index(kind)+10000)
        # Collect feature vectors, batch exact production estimators, replay unchanged
        # production preprocessing/persistence. Avoid thousands of single-row sklearn calls.
        collector=DetectionService(f.building,f.engine.sensors,DetectionStorage(f.path),DetectionConfig())
        keys=set()
        def collect(group,values):keys.add((group,tuple(values)));return None
        collector.model._score=collect
        for clock,readings in seq:
          with patch('detection.preprocessing.datetime',clock_class(clock)):collector._assess_sync(readings)
        cache=batch_cache(model,keys)
        for method in ('rules','hybrid'):
          service=DetectionService(f.building,f.engine.sensors,DetectionStorage(f.path),DetectionConfig())
          service.model._score=(lambda g,v:cache.get((g,tuple(v)))) if method=='hybrid' else (lambda g,v:None)
          first=None;recovered=None;severities=[];disaster_events=[]
          expected='potential_fire' if kind in {'fire','recovery'} else 'abnormal_shaking' if kind=='shaking' else None
          for tick,(clock,readings) in enumerate(seq):
            with patch('detection.preprocessing.datetime',clock_class(clock)):result=service._assess_sync(readings)
            quality={k:v['dataQuality'] for k,v in result['processed']['locations'].items()}
            quality.update({k:v.get('dataQuality','good') for k,v in result['processed']['floors'].items()})
            _,changes=await service.incidents.apply(result['events'],quality,clock.isoformat())
            matching=[e for e in result['events'] if e.incident_type==expected] if expected else []
            if matching and first is None:first=tick
            severities.extend(e.severity for e in matching)
            for change in changes:
              if change['action']=='created' and change['incident']['incidentType'] in {'potential_fire','abnormal_shaking'}:disaster_events.append(change['incident']['incidentType'])
              if change['action']=='resolved' and change['incident']['incidentType']==expected and recovered is None:recovered=tick
            observations.append(dict(seed=seed,scenario=kind,method=method,tick=tick,timestamp=clock.isoformat(),sensor_observations=len(readings),expected_disaster=bool(expected and 10<=tick<30),disaster_evidence=any(e.incident_type in {'potential_fire','abnormal_shaking'} for e in result['events']),event_types=[e.incident_type for e in result['events']],event_severities=[{'type':e.incident_type,'severity':e.severity} for e in result['events']],quality_failures=len(result['processed'].get('invalid',[]))))
          incidents.append(dict(experiment_id=f'{seed}:{kind}:{method}',seed=seed,scenario=kind,method=method,seconds=seconds,sensor_observations=seconds*90,expected_incidents=int(expected is not None),detected_incidents=int(first is not None),missed_incidents=int(expected is not None and first is None),false_disaster_alerts=sum(t!=expected for t in disaster_events),disaster_alerts=len(disaster_events),detection_delay_seconds=first-10 if first is not None else None,recovery_delay_seconds=recovered-30 if recovered is not None else None,max_severity=max(severities,key=lambda x:RISK_ORDER[x]) if severities else None,severity_sequence=list(dict.fromkeys(severities)),incident_types=[i.incident_type for i in service.incidents.list()],resolved=sum(i.status=='resolved' for i in service.incidents.list())))
    save_rows(config.output,'detection_results',samples);save_rows(config.output,'detection_sequences',incidents);save_rows(config.output,'detection_observations',observations)
    summary={g:classification([x['label'] for x in samples if g=='combined' or x['group']==g],[x['prediction'] for x in samples if g=='combined' or x['group']==g],[x['score'] for x in samples if g=='combined' or x['group']==g]) for g in ('environment','vibration','combined')}
    legacy=[x for x in samples if x['seed']==701];summary['stage5_reproduction']=classification([x['label'] for x in legacy],[x['prediction'] for x in legacy]) if legacy else None
    summary['sequence_count']=len(config.seeds)*len(KINDS);summary['unique_sensor_observations']=sum(x['sensor_observations'] for x in incidents if x['method']=='hybrid')
    summary['normal_seconds_per_seed']=config.normal_seconds
    summary['incident_methods']={m:dict(sequences=len(r),expected=sum(x['expected_incidents'] for x in r),detected=sum(x['detected_incidents'] for x in r),missed=sum(x['missed_incidents'] for x in r),false_disaster_alerts=sum(x['false_disaster_alerts'] for x in r),normal_disaster_alerts=sum(x['disaster_alerts'] for x in r if x['scenario']=='normal'),delay_seconds=statistics(x['detection_delay_seconds'] for x in r),recovery_seconds=statistics(x['recovery_delay_seconds'] for x in r)) for m in ('rules','hybrid') for r in [[x for x in incidents if x['method']==m]]}
    return summary
