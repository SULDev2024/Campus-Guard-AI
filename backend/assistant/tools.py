"""Fixed tool registry: typed parameters, existing services, controlled actions."""
from dataclasses import dataclass
from typing import Literal
from pydantic import Field
from navigation.router import calculate_route,RouteUnavailableError
from emergency.service import AssistanceRequest,SessionRequest
from .models import StrictModel,Profile,FrontendAction


class Empty(StrictModel): pass
class Location(StrictModel): location_id:str=Field(min_length=1,max_length=100)
class Floor(StrictModel): floor_id:str=Field(min_length=1,max_length=100)
class Normal(StrictModel):
    source:str=Field(min_length=1,max_length=100)
    destination:str=Field(min_length=1,max_length=100)
    preference:Literal['shortest','stairs','elevator','step_free']='shortest'
class Sensors(StrictModel):
    location_id:str|None=None
    floor_id:str|None=None
    sensor_type:Literal['temperature','smoke','vibration','air_quality','occupancy']|None=None
class Area(StrictModel):
    location_id:str|None=None
    floor_id:str|None=None
class Incidents(StrictModel):
    incident_type:Literal['potential_fire','abnormal_shaking','sensor_failure','environmental_anomaly','occupancy_anomaly','air_quality_anomaly']|None=None
class Emergency(StrictModel):
    source:str=Field(min_length=1,max_length=100)
    profile:Profile='standard'
class Assistance(Location): requirement:str=Field(min_length=1,max_length=80)


@dataclass(frozen=True)
class Tool:
    schema:type[StrictModel]
    description:str


REGISTRY={
 'find_room':Tool(Location,'Find a canonical classroom'),
 'show_floor':Tool(Floor,'Select a canonical floor'),
 'get_room_information':Tool(Location,'Read building room metadata'),
 'calculate_normal_route':Tool(Normal,'Calculate normal navigation using the shared graph'),
 'get_sensor_readings':Tool(Sensors,'Read available current telemetry; unavailable is not zero'),
 'get_occupancy_summary':Tool(Area,'Read current occupancy coverage from the dashboard'),
 'get_risk_assessment':Tool(Area,'Read current modeled risk and quality'),
 'get_active_incidents':Tool(Incidents,'Read unresolved simulated incidents'),
 'focus_incident_location':Tool(Incidents,'Focus a reported incident location'),
 'get_exit_availability':Tool(Empty,'Read modeled exit restrictions'),
 'calculate_emergency_route':Tool(Emergency,'Read-only emergency preview using the shared emergency engine'),
 'explain_emergency_route':Tool(Emergency,'Reassess and explain a current emergency preview'),
 'prepare_assistance_request':Tool(Assistance,'Prepare local assistance; does not persist'),
 'prepare_evacuation_session':Tool(Emergency,'Prepare a persistent evacuation session; does not persist'),
}


def action(kind,**payload):return FrontendAction(type=kind,payload=payload).model_dump()


class ToolRegistry:
    def __init__(self,building,graph,engine,detection,emergency,dashboard):
        self.building,self.graph,self.engine,self.detection,self.emergency,self.dashboard=building,graph,engine,detection,emergency,dashboard
        self.rooms={r['id']:r|{'floorId':f['id']} for f in building['floors'] for r in f['rooms']}
        self.floors={f['id']:f for f in building['floors']}
        self.endpoints={r.path:r.endpoint for r in emergency.make_router().routes if 'POST' in r.methods}

    def validate(self,name,params):
        if name not in REGISTRY:raise ValueError('Unsupported tool')
        args=REGISTRY[name].schema.model_validate(params)
        for key in ['location_id','source','destination']:
            value=getattr(args,key,None)
            if value is not None and value not in self.graph:raise ValueError('Unknown navigation location')
        if getattr(args,'floor_id',None) is not None and args.floor_id not in self.floors:raise ValueError('Unknown floor')
        return args

    async def execute(self,name,params):
        a=self.validate(name,params); actions=[]
        if name in {'find_room','get_room_information'}:
            if a.location_id not in self.rooms:raise ValueError('That location is not a classroom')
            room=self.rooms[a.location_id];data={'room':room}
            text=f"Room {room['number']} · {self.floors[room['floorId']]['name']} · {room['name']}."
            if 'capacity' in room:text+=f" Configured capacity: {room['capacity']} people."
            actions=[action('focus_room',location_id=a.location_id)]
        elif name=='show_floor':
            data={'floorId':a.floor_id,'name':self.floors[a.floor_id]['name']};text=f"Showing {data['name']}.";actions=[action('select_floor',floor_id=a.floor_id)]
        elif name=='calculate_normal_route':
            state=self.emergency.state()
            if state['shakingActive'] or state['postShakingAssessmentRequired'] or state['conflictingHazards']:
                data=self.emergency.route(a.source);text=data['message'];actions=[action('clear_route')]
            else:
                data=calculate_route(self.graph,a.source,a.destination,a.preference)
                prohibited={frozenset((x['fromNodeId'],x['toNodeId'])) for x in self.emergency.associations() if not x['available']}
                intersects=any(frozenset((s['fromNodeId'],s['toNodeId'])) in prohibited for s in data['segments'])
                text=f"Normal indoor route: {data['source']} to {data['destination']}, {data['totalWalkingDistanceM']} m walking, about {data['estimatedTravelTimeSeconds']} seconds. This is not emergency guidance."
                if intersects:
                    text+=' It intersects an active modeled restriction. Select Emergency Mode instead.';actions=[action('clear_route')]
                else:actions=[action('display_normal_route',source=a.source,destination=a.destination,preference=a.preference)]
        elif name=='get_sensor_readings':
            if not a.location_id and not a.floor_id:raise ValueError('Choose a room or floor for sensor readings')
            readings=[s for s in self.engine.snapshot() if (not a.location_id or s['associatedElementId']==a.location_id) and (not a.floor_id or s['floorId']==a.floor_id) and (not a.sensor_type or s['type']==a.sensor_type)]
            data={'readings':readings,'dataSource':'simulated'}
            text=' '.join(f"{s['locationName']} {s['type'].replace('_',' ')}: "+(f"{s['currentReading']} {s['unit']}" if s['status']=='online' and s['currentReading'] is not None else 'unavailable ('+s['status']+')')+f" at {s['timestamp']}." for s in readings[:8]) or 'No sensors of that type are registered at the selected location.'
            if a.location_id in self.rooms:actions=[action('open_sensor_details',location_id=a.location_id)]
        elif name=='get_occupancy_summary':
            overview=self.dashboard.overview()
            if a.location_id:
                readings=[s for s in self.engine.snapshot() if s['associatedElementId']==a.location_id and s['type']=='occupancy']
                value=readings[0]['currentReading'] if readings and readings[0]['status']=='online' else None
                data={'locationId':a.location_id,'occupancy':value,'timestamp':readings[0]['timestamp'] if readings else overview['telemetryTimestamp']}
            elif a.floor_id:
                data=next(f for f in overview['floors'] if f['floorId']==a.floor_id)|{'timestamp':overview['telemetryTimestamp']}
            else:data={k:overview[k] for k in ['occupancy','knownOccupancy','telemetryTimestamp','stale']}
            text=(f"Estimated occupancy: {data['occupancy']} people." if data['occupancy'] is not None and not overview['stale'] else 'Occupancy is incomplete or outdated; unavailable readings are not counted as zero.')+f" Simulated observation: {data.get('timestamp') or data.get('telemetryTimestamp') or 'unavailable'}."
        elif name=='get_risk_assessment':
            r=self.detection.current['locations'].get(a.location_id) if a.location_id else self.detection.current['floors'].get(a.floor_id) if a.floor_id else self.detection.current['building']
            data=r.to_dict() if r else {'riskLevel':'unknown','dataQuality':'unavailable'}
            text=f"Modeled risk: {data['riskLevel']}; data quality: {data['dataQuality']}; assessment timestamp: {data.get('timestamp') or 'unavailable'}. "+' '.join(data.get('reasons',[]))+' This is not a structural integrity assessment or proof of safety.'
        elif name in {'get_active_incidents','focus_incident_location'}:
            items=[i.to_dict() for i in self.detection.incidents.list(active_only=True)]
            if a.incident_type:items=[i for i in items if i['incidentType']==a.incident_type]
            data={'incidents':items,'count':len(items)}
            text='No active simulated incidents are reported. Missing sensor evidence is not proof of safety.' if not items else f"{len(items)} active simulated incident(s): "+'; '.join(f"{i['incidentType'].replace('_',' ')} ({i['severity']}) at {', '.join(i['affectedLocationIds'] or i['floorIds'])}, updated {i['lastUpdatedAt']}" for i in items[:6])+'.'
            if items and name=='focus_incident_location':
                first=items[0];location=(first['affectedLocationIds'] or first['floorIds'])[0]
                text+=' Focusing the first reported location.'
                actions=[action('open_hazard_view'),action('highlight_incident',incident_id=first['incidentId'],location_id=location)]
        elif name=='get_exit_availability':
            data={'exits':self.dashboard.overview()['exits']}
            text=' '.join(f"{e['name']}: {'available in this model' if e['available'] else 'unavailable: '+str(e['blockingReason'])}." for e in data['exits'])+' Modeled availability is not a safety guarantee.'
            actions=[action('show_exit_status')]
        elif name in {'calculate_emergency_route','explain_emergency_route'}:
            data=self.emergency.route(a.source,a.profile)
            if data['available']:
                r=data['preferredRoute'];text=f"Available modeled evacuation route from {r['source']} to {r['destination']}: {r['totalDistanceM']} m, about {r['estimatedTravelTimeSeconds']} seconds. {r['recommendedReason']}"
            else:
                text=data['message']
                reasons=list(dict.fromkeys(x['blockingReason'] for x in data.get('restrictions',[]) if isinstance(x,dict) and x.get('blockingReason')))
                if reasons:text+=' '+' '.join(reasons[:3])
            text+=f' Modeled profile: {a.profile}. Fictional simulation; follow authorized emergency guidance. This is a live preview, not a persistent evacuation session.'
            actions=[action('display_emergency_route',source=a.source,profile=a.profile)]
        elif name=='prepare_assistance_request':
            data=a.model_dump();text=f"Prepare a LOCAL SIMULATED assistance request at {a.location_id}: {a.requirement}. No responder will be contacted. Confirm to store it."
            actions=[action('open_assistance_form',location_id=a.location_id,requirement=a.requirement)]
        elif name=='prepare_evacuation_session':
            data=self.emergency.route(a.source,a.profile);text=f"Start a persistent simulated evacuation session at {a.source}, profile {a.profile}? Current preview: {data['status']}. Confirmation is required."
        else:raise ValueError('Unsupported tool')
        return {'tool':name,'parameters':a.model_dump(),'data':data,'text':text,'actions':actions}

    async def commit_assistance(self,params):
        a=self.validate('prepare_assistance_request',params)
        return await self.endpoints['/api/emergency/assistance'](AssistanceRequest(location_id=a.location_id,requirement=a.requirement))

    async def commit_session(self,params):
        a=self.validate('prepare_evacuation_session',params)
        return await self.endpoints['/api/emergency/sessions'](SessionRequest(source=a.source,accessibility_profile=a.profile))

    async def end_session(self,session_id):
        return await self.endpoints['/api/emergency/sessions/{session_id}/end'](session_id)
