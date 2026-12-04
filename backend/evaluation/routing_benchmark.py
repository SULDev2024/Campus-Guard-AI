import asyncio, copy
from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
from dataclasses import replace
from .fixture import Fixture
from .scenarios import scenarios
from .baselines import baseline,validate_path,eligible_exists
from .metrics import statistics,rate,save_rows,timestamp
from emergency.config import POLICY

def setup(f,scenario,closures):
    f.emergency.storage.clear_overrides()
    for element in closures:
        f.emergency.storage.save_override(dict(overrideId=element,elementId=element,overrideType='availability',unavailable=True,updatedAt=timestamp()))
    original=f.emergency.associations
    associations=original()
    # Controlled graph-policy evidence uses canonical IDs; not mislabeled sensor-detected incidents.
    for a in associations:
        a.update(riskLevel='normal',dataQuality='good')
        if scenario.special in {'room-203','floor-2-corridor'}:
            ids={f.graph.nodes[a[k]].get('associated_element_id') for k in ('fromNodeId','toNodeId')}
            if scenario.special in ids and not(scenario.special.startswith('room') and a['connectionType']=='corridor-connector'):a.update(available=False,riskLevel='critical')
        if scenario.special in {'missing','stale'} and 'room-306' in {f.graph.nodes[a[k]].get('associated_element_id') for k in ('fromNodeId','toNodeId')}:a.update(available=False,riskLevel='unknown',dataQuality=scenario.special)
    return associations

def run(config):
    rows=[]
    with TemporaryDirectory(dir=Path(config.output)/'raw') as directory:
      f=Fixture(directory)
      rooms=[r['id'] for fl in f.building['floors'] for r in fl['rooms']]
      for _ in range(config.warmup):
       f.emergency.route('room-306');baseline(f.graph,f.building,'room-306',f.emergency.associations(),'shortest');baseline(f.graph,f.building,'room-306',f.emergency.associations(),'static')
      for scenario in scenarios():
       sources=[r for r in rooms if (not scenario.id=='ground_step_free' or r.startswith('room-1')) and (not scenario.id=='upper_step_free' or not r.startswith('room-1'))]
       for source in sources:
        for repetition in range(config.repetitions):
         retained={}
         for step,closures in enumerate(scenario.timeline):
          associations=setup(f,scenario,closures)
          paused=scenario.special in {'shaking','post_shaking'}
          congestion={frozenset((a,b)):1. for a,b in f.graph.edges if f.graph.nodes[a].get('associated_element_id')=='stair-west'} if scenario.special=='congestion' else {}
          eligible=eligible_exists(f.graph,f.building,source,associations,scenario.profile,paused)
          for method in ('shortest','static','dynamic'):
           started=perf_counter();computed=step==0 or method=='dynamic'
           if method=='dynamic':
            state=dict(conflictingHazards=False,shakingActive=scenario.special=='shaking',postShakingAssessmentRequired=scenario.special=='post_shaking',postShakingCleared=False,activeIncidents=[])
            with patch.object(f.emergency,'associations',return_value=associations),patch.object(f.emergency,'state',return_value=state),patch('emergency.service.POLICY',replace(POLICY,occupancy_congestion_enabled=False)):
             if congestion:f.emergency.storage.save_override(dict(overrideId='congestion',elementId='stair-west',overrideType='congestion',congestion=1.,updatedAt=timestamp()))
             result=f.emergency.route(source,scenario.profile)
            rr=result.get('preferredRoute');route=dict(nodes=[n['id'] for n in rr['nodes']],distance=rr['totalDistanceM'],travel_seconds=rr['estimatedTravelTimeSeconds'],exit=rr['destinationId']) if rr else None
            status=result['status']
           elif computed:route=baseline(f.graph,f.building,source,associations,method,scenario.profile,congestion);status='available' if route else 'unavailable'
           else:route,status=retained[method]
           elapsed=(perf_counter()-started)*1000 if computed else None
           retained[method]=(route,status)
           violations=validate_path(f.graph,route['nodes'] if route else [],associations,scenario.profile,paused)
           valid=bool(route) and not any(violations.values())
           rows.append(dict(experiment_id=f'{scenario.id}:{source}:{repetition}:{step}:{method}',timestamp=timestamp(),scenario=scenario.id,source=source,profile=scenario.profile,repetition=repetition,step=step,method=method,status=status,route_available=bool(route),eligible_route=valid,oracle_eligible_exists=eligible,correct_unavailable=not route and not eligible,assistance_required=status=='assistance_required',distance_m=route['distance'] if route else None,travel_seconds=route['travel_seconds'] if route else None,calculation_ms=elapsed,stale_route=bool(step and route and any(violations.values())),path=route['nodes'] if route else [],**violations))
    save_rows(config.output,'routing_results',rows)
    summary={}
    for method in ('shortest','static','dynamic'):
      r=[x for x in rows if x['method']==method]
      summary[method]=dict(requests=len(r),available=sum(x['route_available'] for x in r),eligible=sum(x['eligible_route'] for x in r),correct_unavailable=sum(x['correct_unavailable'] for x in r),assistance_required=sum(x['assistance_required'] for x in r),availability=rate(sum(x['route_available'] for x in r),len(r)),eligible_rate=rate(sum(x['eligible_route'] for x in r),len(r)),prohibited_edges=sum(x['prohibited'] for x in r),accessibility_violations=sum(x['accessibility'] for x in r),elevator_violations=sum(x['elevator'] for x in r),paused_guidance=sum(x['paused'] for x in r),stale_routes=sum(x['stale_route'] for x in r),initial_ms=statistics(x['calculation_ms'] for x in r if x['step']==0),recalculation_ms=statistics(x['calculation_ms'] for x in r if x['step']>0),distance_m=statistics(x['distance_m'] for x in r if x['eligible_route']),travel_seconds=statistics(x['travel_seconds'] for x in r if x['eligible_route']))
    # Matched pairs only; policy-violating and unavailable routes excluded.
    matched=[];lookup={(x['scenario'],x['source'],x['repetition'],x['step'],x['method']):x for x in rows}
    for x in rows:
      if x['method']!='dynamic' or not x['eligible_route']:continue
      for method in ('shortest','static'):
       y=lookup[(*[x[k] for k in ('scenario','source','repetition','step')],method)]
       if y['eligible_route']:matched.append(dict(scenario=x['scenario'],source=x['source'],repetition=x['repetition'],step=x['step'],baseline=method,baseline_m=y['distance_m'],dynamic_m=x['distance_m'],difference_m=x['distance_m']-y['distance_m']))
    save_rows(config.output,'matched_distances',matched)
    return dict(methods=summary,scenario_count=len(scenarios()),unique_scenario_sources=len({(x['scenario'],x['source']) for x in rows}),matched={m:dict(count=len([x for x in matched if x['baseline']==m]),difference_m=statistics(x['difference_m'] for x in matched if x['baseline']==m)) for m in ('shortest','static')})

async def dynamic_run(config):
    rows=[]
    with TemporaryDirectory(dir=Path(config.output)/'raw') as directory:
      f=Fixture(directory)
      create=next(r.endpoint for r in f.emergency.make_router().routes if r.path=='/api/emergency/sessions' and 'POST' in r.methods)
      from emergency.service import SessionRequest
      for repetition in range(config.repetitions):
       f.emergency.storage.clear_overrides();session=await create(SessionRequest(source='room-306'))
       key=object();queue=asyncio.Queue(maxsize=16);f.emergency.clients[key]=queue;f.emergency.subscriptions[key]=session['sessionId']
       for step in range(2):
        stair=session['route']['staircasesUsed'][0] if session.get('route') else 'stair-east'
        f.emergency.storage.save_override(dict(overrideId=stair,elementId=stair,overrideType='availability',unavailable=True,updatedAt=timestamp()))
        t0=perf_counter();events=[]
        original=f.emergency.broadcast
        async def capture(message):
            events.append((message['type'],(perf_counter()-t0)*1000,copy.deepcopy(message)))
            await original(message)
        previous=session['routeVersion']
        with patch.object(f.emergency,'broadcast',side_effect=capture):await f.emergency.refresh_sessions('evaluation_hazard')
        invalid=next((t for k,t,_ in events if k=='route_invalidated'),None);updated=next((t for k,t,_ in events if k=='route_update'),None)
        v=validate_path(f.graph,[n['id'] for n in (session.get('route') or {}).get('nodes',[])],f.emergency.associations())
        rows.append(dict(experiment_id=f'dynamic:{repetition}:{step}',timestamp=timestamp(),repetition=repetition,step=step,source='room-306',closed_stair=stair,previous_version=previous,new_version=session['routeVersion'],status=session['routeStatus'],invalidation_ms=invalid,update_ms=updated,new_route_ms=updated if session.get('route') else None,automatic_reroute=bool(session.get('route')),ordered_invalidation=invalid is not None and updated is not None and invalid<=updated,violations=sum(v.values()),events=[e[2] for e in events]))
       session['status']='ended';f.emergency.clients.pop(key);f.emergency.subscriptions.pop(key)
    save_rows(config.output,'dynamic_rerouting_results',rows)
    return dict(changes=len(rows),invalidations=sum(x['invalidation_ms'] is not None for x in rows),automatic_reroutes=sum(x['automatic_reroute'] for x in rows),ordered_invalidation=sum(x['ordered_invalidation'] for x in rows),violations=sum(x['violations'] for x in rows),invalidation_ms=statistics(x['invalidation_ms'] for x in rows),update_ms=statistics(x['update_ms'] for x in rows),new_route_ms=statistics(x['new_route_ms'] for x in rows))

