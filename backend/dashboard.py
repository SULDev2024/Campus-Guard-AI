"""Read-only control-center projections over existing live state and SQLite history."""
import asyncio
import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query


def timestamp(): return datetime.now(timezone.utc).isoformat()


class Dashboard:
    def __init__(self, engine, detection, emergency):
        self.engine, self.detection, self.emergency = engine, detection, emergency
        self.building = engine.building

    def overview(self):
        sensors = self.engine.snapshot()
        incidents = [i.to_dict() for i in self.detection.incidents.list(active_only=True)]
        sessions = [s for s in self.emergency.sessions.values() if s['status'] == 'active']
        with closing(sqlite3.connect(self.emergency.storage.path)) as db:
            assistance=[{'locationId':r[0],'status':r[1],'count':r[2]} for r in db.execute("SELECT json_extract(payload,'$.locationId'),json_extract(payload,'$.status'),COUNT(*) FROM emergency_assistance GROUP BY 1,2")]
        risks = [r.to_dict() for r in self.detection.current['locations'].values()]
        associations = self.emergency.associations()
        exits = []
        for item in self.building['emergencyExits']:
            blocked = [a for a in associations if item['id'] in {a['fromNodeId'], a['toNodeId']} and not a['available']]
            node = self.emergency.graph.nodes[item['id']]
            exits.append({'exitId':item['id'],'name':item['name'],'floorId':node['floor_id'],
                'available':not blocked,'blockingReason':next((a['blockingReason'] for a in blocked),None),
                'incidentId':next((a['supportingIncidentId'] for a in blocked if a['supportingIncidentId']),None),
                'assignedSessions':sum(s.get('route',{}).get('destinationId') == item['id'] for s in sessions if s.get('route')),
                'updatedAt':max([self.detection.last_analyzed_at or '']+[o['updatedAt'] for o in self.emergency.storage.list_overrides() if o['elementId']==item['id']]) or None})
        floors = []
        ranks = {'unknown':-1,'normal':0,'warning':1,'high':2,'critical':3}
        for floor in self.building['floors']:
            values = [s for s in sensors if s['floorId'] == floor['id']]
            occupancy = [s for s in values if s['type'] == 'occupancy']
            fresh = [s for s in occupancy if s['status'] == 'online' and s['currentReading'] is not None]
            complete = len(fresh) == len(floor['rooms'])
            known = sum(s['currentReading'] for s in fresh)
            floor_risks = [r for r in risks if r['floorId'] == floor['id']]
            floors.append({'floorId':floor['id'],'name':floor['name'],'occupancy':known if complete else None,
                'knownOccupancy':known,'occupancyCoverage':f'{len(fresh)}/{len(floor["rooms"])}',
                'onlineSensors':sum(s['status']=='online' for s in values),'totalSensors':len(values),
                'activeIncidents':sum(floor['id'] in i['floorIds'] for i in incidents),
                'highestKnownRisk':max((r['riskLevel'] for r in floor_risks),key=lambda r:ranks[r],default='unknown'),
                'dataQuality':'good' if all(s['status']=='online' for s in values) and floor_risks else 'incomplete',
                'assistanceRequests':sum(a['count'] for a in assistance if a['status']!='resolved' and self.emergency.graph.nodes[a['locationId']]['floor_id']==floor['id'])})
        latest = self.detection.last_analyzed_at
        stale = not latest or (datetime.now(timezone.utc)-datetime.fromisoformat(latest)).total_seconds()>10
        return {'timestamp':timestamp(),'telemetryTimestamp':latest,'stale':stale,'simulationOnly':True,
            'sensors':{'total':len(sensors),'online':sum(s['status']=='online' for s in sensors),
                       'offlineOrStale':sum(s['status']!='online' for s in sensors)},
            'activeIncidents':len(incidents),'highRiskLocations':sum(r['riskLevel']=='high' for r in risks),
            'criticalRiskLocations':sum(r['riskLevel']=='critical' for r in risks),
            'occupancy':sum(f['occupancy'] for f in floors) if all(f['occupancy'] is not None for f in floors) else None,
            'knownOccupancy':sum(f['knownOccupancy'] for f in floors),'floors':floors,'exits':exits,
            'availableExits':sum(e['available'] for e in exits),'activeSessions':len(sessions),
            'pendingAssistance':sum(a['count'] for a in assistance if a['status']=='requested'),
            'emergencyState':self.emergency.state(),'simulation':self.engine.simulation_status(),
            'overrides':self.emergency.storage.list_overrides()}

    def events(self, limit=50, offset=0, category=None):
        # Each source is a real stored event; JSON wrappers normalize only its schema.
        with closing(sqlite3.connect(self.emergency.storage.path)) as db:
            db.row_factory = sqlite3.Row
            query = """SELECT 'incident' category, CAST(id AS TEXT) id, timestamp, action,
                         incident_id reference, detail message FROM incident_events
                       UNION ALL SELECT category,CAST(id AS TEXT),timestamp,action,reference,payload
                         FROM control_events"""
            params=[]
            if category:
                query='SELECT * FROM ('+query+') WHERE category=?'; params=[category]
            total=db.execute('SELECT COUNT(*) FROM ('+query+')',params).fetchone()[0]
            rows=db.execute('SELECT * FROM ('+query+') ORDER BY timestamp DESC,id DESC LIMIT ? OFFSET ?',[*params,limit,offset]).fetchall()
            return {'events':[dict(r) for r in rows],'total':total,'limit':limit,'offset':offset}

    def analytics(self):
        with closing(sqlite3.connect(self.emergency.storage.path)) as db:
            db.row_factory=sqlite3.Row
            by_type=dict(db.execute('SELECT incident_type,COUNT(*) FROM incidents GROUP BY incident_type').fetchall())
            by_severity=dict(db.execute('SELECT severity,COUNT(*) FROM incidents GROUP BY severity').fetchall())
            ack=db.execute("SELECT AVG((julianday(acknowledged_at)-julianday(detected_at))*86400),COUNT(*) FROM incidents WHERE acknowledged_at IS NOT NULL").fetchone()
            routes=[json.loads(r[0]) | {'storedVersion':r[1]} for r in db.execute('SELECT payload,version FROM emergency_routes ORDER BY id DESC LIMIT 500')]
            availability=[dict(r) for r in db.execute("SELECT substr(COALESCE(observed_at,timestamp),1,16) minute,ROUND(100.0*SUM(status='online')/COUNT(*),2) onlinePercent,COUNT(*) samples FROM readings WHERE observed_at IS NOT NULL OR status='online' GROUP BY minute ORDER BY minute DESC LIMIT 60")][::-1]
            requests=[json.loads(r[0]) for r in db.execute('SELECT payload FROM emergency_assistance')]
            times=[r['route']['calculationTimeMs'] for r in routes if r.get('route') and r['route'].get('calculationTimeMs') is not None]
        evaluation=json.loads((Path(__file__).parent/'detection/evaluation_run.json').read_text(encoding='utf-8-sig'))
        return {'timestamp':timestamp(),'incidentsByType':by_type,'incidentsBySeverity':by_severity,
            'averageAcknowledgmentSeconds':ack[0],'acknowledgmentSampleCount':ack[1],
            'averageRouteCalculationMs':sum(times)/len(times) if times else None,'routeTimingSampleCount':len(times),
            'routeInvalidations':sum(bool(r.get('invalidationReason')) for r in routes),
            'unavailableRouteResults':sum(r.get('status')=='unavailable' for r in routes),
            'routeRecalculations':sum(r['storedVersion']>1 for r in routes),
            'routeHistoryWindow':len(routes),'sensorAvailability':availability,
            'assistanceByStatus':dict(Counter(r['status'] for r in requests)), 'syntheticEvaluation':evaluation,
            'methodology':'Incidents within retained SQLite history. Route metrics cover at most the latest 500 session snapshots; ended sessions do not add calculations. Availability is percent stored observations online per UTC observation minute (last 60 populated minutes). Legacy offline rows without observation timestamps are excluded; missing observations are not counted as online. Occupancy is a current estimate, not tracked movement.'}

    def router(self):
        router=APIRouter(prefix='/api/dashboard',tags=['control center simulation'])
        @router.get('/overview')
        async def overview(): return self.overview()
        @router.get('/sessions')
        async def sessions(limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)):
            active=[s for s in self.emergency.sessions.values() if s['status']=='active']
            return {'sessions':[{k:v for k,v in s.items() if k not in {'route','restrictions'}} | {'selectedExit':(s.get('route') or {}).get('destinationId')} for s in active[offset:offset+limit]],'total':len(active)}
        @router.get('/events')
        async def events(limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0),category:Literal['incident','route','assistance','override']|None=None):
            return await asyncio.to_thread(self.events,limit,offset,category)
        @router.get('/analytics')
        async def analytics(): return await asyncio.to_thread(self.analytics)
        @router.get('/incidents')
        async def incidents(limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),floor_id:str|None=None,
                            location_id:str|None=None,status:Literal['active','acknowledged','recovering','resolved']|None=None,
                            severity:Literal['warning','high','critical']|None=None,incident_type:str|None=None,
                            since:datetime|None=None,until:datetime|None=None):
            if floor_id and floor_id not in {f['id'] for f in self.building['floors']}: raise HTTPException(404,'Unknown floor')
            if location_id and location_id not in self.emergency.graph: raise HTTPException(404,'Unknown location')
            if since and until and since>until: raise HTTPException(422,'Invalid time range')
            clauses=[]; args=[]
            for column,value in [('status',status),('severity',severity),('incident_type',incident_type)]:
                if value: clauses.append(column+'=?'); args.append(value)
            for column,value in [('floor_ids',floor_id),('affected_location_ids',location_id)]:
                if value: clauses.append(f'EXISTS(SELECT 1 FROM json_each({column}) WHERE value=?)'); args.append(value)
            for operator,value in [('>=',since),('<=',until)]:
                if value: clauses.append('julianday(detected_at)'+operator+'julianday(?)'); args.append(value.isoformat())
            where=' WHERE '+' AND '.join(clauses) if clauses else ''
            with closing(self.detection.storage._connect()) as db:
                total=db.execute('SELECT COUNT(*) FROM incidents'+where,args).fetchone()[0]
                rows=db.execute('SELECT * FROM incidents'+where+' ORDER BY detected_at DESC LIMIT ? OFFSET ?',[*args,limit,offset]).fetchall()
            return {'incidents':[self.detection.storage._decode_incident(dict(r)) for r in rows],'total':total,'limit':limit,'offset':offset}
        return router
