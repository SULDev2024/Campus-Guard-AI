import asyncio
from collections import OrderedDict
from datetime import datetime,timezone
import secrets
import sqlite3
from time import monotonic
from fastapi import HTTPException
from .entities import extract,arguments
from .intents import recognize,CAPABILITIES
from .models import MessageRequest,Response
from .providers import IntentProvider
from .tools import REGISTRY
from navigation.router import RouteUnavailableError

INTENT_TOOL={'find_room':'find_room','show_floor':'show_floor','normal_route':'calculate_normal_route',
 'room_information':'get_room_information','sensor_readings':'get_sensor_readings','occupancy':'get_occupancy_summary',
 'risk':'get_risk_assessment','active_incidents':'get_active_incidents','incident_location':'focus_incident_location',
 'exit_availability':'get_exit_availability','emergency_route':'calculate_emergency_route',
 'explain_route':'explain_emergency_route','assistance':'prepare_assistance_request','start_session':'prepare_evacuation_session'}
REQUIRED={'find_room':['location_id'],'show_floor':['floor_id'],'room_information':['location_id'],
 'normal_route':['source','destination'],'emergency_route':['source'],'start_session':['source'],
 'explain_route':['source'],'assistance':['location_id','requirement']}
QUESTIONS={'source':'Which room are you selecting as the starting location?',
 'destination':'Which room would you like to reach?','location_id':'Which room are you referring to?',
 'floor_id':'Which floor would you like to view?','requirement':'What assistance should this local simulation request describe?'}


def confirmation_view(pending):
    return {'token':pending['token'],'kind':pending['kind'],'expiresInSeconds':max(0,int(pending['expires']-monotonic())),
            'parameters':pending['parameters'],'label':{'assistance':'Confirm local assistance','start_session':'Confirm persistent session','end_session':'Confirm end session'}[pending['kind']]}


class AssistantService:
    def __init__(self,tools,provider=None):
        self.tools=tools;self.provider=provider or IntentProvider();self.sessions=OrderedDict()
        self.ttl=1800;self.capacity=256

    def status(self):
        return {'available':True,**self.provider.status(),'defaultMethod':'deterministic intent and entity recognition; not a large language model',
                'capabilities':CAPABILITIES,'tools':{k:v.schema.model_json_schema() for k,v in REGISTRY.items()},
                'sessionTtlSeconds':self.ttl,'maxSessionMessages':20,'simulationOnly':True}

    def session(self,session_id):
        for key,value in list(self.sessions.items()):
            if monotonic()-value['touched']>self.ttl and not value['lock'].locked():self.sessions.pop(key,None)
        if session_id:
            if session_id not in self.sessions:raise HTTPException(404,'Conversation expired or unknown. Clear the conversation to start again.')
            self.sessions.move_to_end(session_id);return session_id,self.sessions[session_id]
        if len(self.sessions)>=self.capacity:raise HTTPException(429,'Assistant conversation capacity reached; retry later.')
        key=secrets.token_urlsafe(32);state={'touched':monotonic(),'lock':asyncio.Lock(),'history':[],'context':{},'pending':None,'confirmation':None}
        self.sessions[key]=state;return key,state

    def clear(self,session_id):
        self.sessions.pop(session_id,None)
        return {'status':'cleared','persistentStateChanged':False}

    async def message(self,request:MessageRequest):
        if not request.message.strip():raise HTTPException(422,'Message cannot be blank')
        if request.context.current_location_id and request.context.current_location_id not in self.tools.graph:raise HTTPException(422,'Unknown selected current location')
        session_id,state=self.session(request.session_id)
        async with state['lock']:
            state['touched']=monotonic();state['history']=(state['history']+[request.message[:1000]])[-20:]
            context=state['context']
            if request.context.current_location_id:context['current_location']=request.context.current_location_id
            def respond(text,intent='unknown',entities=None,result=None,actions=None,clarification=None,confirmation=None,provider=None):
                return Response(session_id=session_id,response=text,intent=intent,entities={k:v for k,v in (entities or {}).items() if not k.startswith('_')},
                    tool_results=[result] if result else [],actions=actions or [],clarification=clarification,confirmation=confirmation,
                    timestamp=datetime.now(timezone.utc).isoformat(),provider=provider or self.provider.status()).model_dump()
            if request.confirmation_token:
                pending=state['confirmation'];state['confirmation']=None
                if not pending or not secrets.compare_digest(pending['token'],request.confirmation_token) or pending['expires']<monotonic() or pending['mode']!=request.context.ui_mode or request.context.ui_mode=='admin':
                    return respond('That confirmation is expired, already used, or not valid in this interface. Please prepare the action again.','unsupported')
                try:
                    if pending['kind']=='assistance':
                        item=await self.tools.commit_assistance(pending['parameters'])
                        return respond(f"Local simulated assistance request {item['requestId']} is requested at {item['locationId']}. No responder was contacted.",'assistance',result={'tool':'create_confirmed_assistance','data':item})
                    if pending['kind']=='start_session':
                        item=await self.tools.commit_session(pending['parameters']);context['evacuation_session']=item['sessionId']
                        return respond(f"Persistent simulated evacuation session {item['sessionId']} started. Current route status: {item['routeStatus']}.",'start_session',result={'tool':'create_confirmed_session','data':item},actions=[{'type':'adopt_emergency_session','payload':{'session_id':item['sessionId']}}])
                    if pending['kind']=='end_session':
                        item=await self.tools.end_session(context['evacuation_session']);context.pop('evacuation_session',None)
                        return respond('The assistant-started evacuation session has ended. This does not establish that anyone physically evacuated.','end_session',result={'tool':'end_confirmed_session','data':item},actions=[{'type':'adopt_emergency_session','payload':{'session_id':item['sessionId']}}])
                except (ValueError,HTTPException) as error:return respond('The confirmed action could not be completed: '+str(getattr(error,'detail',error)),'unsupported')
                except (sqlite3.Error,TimeoutError):return respond('Application storage is unavailable. No successful persistence is confirmed; check the existing session/request panel before retrying.','unsupported')
            text=request.message.lower().strip()
            if text in {'cancel','no','never mind'}:
                state['confirmation']=state['pending']=None;return respond('Canceled. No persistent application action was performed.','capabilities')
            if text in {'yes','confirm','do it'} and state['confirmation']:
                pending=state['confirmation']
                if pending['expires']<monotonic() or pending['mode']!=request.context.ui_mode or request.context.ui_mode=='admin':
                    state['confirmation']=None
                    return respond('The prepared confirmation is expired or unavailable in this interface. Prepare the action again.','unsupported')
                return respond('Use the explicit confirmation button for the prepared action. No persistent action has been performed.',pending['kind'],confirmation=confirmation_view(pending))
            state['confirmation']=None
            values,invalid=extract(request.message,self.tools.building,context)
            if invalid and recognize(request.message)!='unsupported':
                state['pending']=None
                return respond('Unknown location: '+', '.join(invalid)+'. Choose a classroom or floor from the existing building.','unknown',values)
            if values.get('_explicit_current'):context['current_location']=values['_explicit_current']
            intent=recognize(request.message); provider=self.provider.status()
            pending=state['pending']
            if pending and intent in {'unknown','find_room','room_information'} and (values.get('location_id') or values.get('floor_id') or values.get('profile')):
                intent=pending['intent'];combined=pending['values']|values
                missing=pending['missing']
                if 'source' in missing and values.get('location_id'):combined['source']=values['location_id']
                elif 'destination' in missing and values.get('location_id'):combined['destination']=values['location_id']
                values=combined
            elif intent=='unknown' and values.get('_explicit_current'):intent='room_information'
            if intent=='unknown':
                interpreted=await self.provider.interpret(request.message)
                provider=self.provider.status()
                if interpreted and interpreted!='unknown':intent=interpreted;provider=provider|{'active':'ollama_intent_with_validated_tools'}
            if intent=='unsupported':
                state['pending']=None
                return respond('I cannot change hazards, simulations, clearance, or incident status, execute code, or contact emergency services. I can show live data and modeled routes.','unsupported',values)
            if intent in {'unknown','capabilities'}:
                state['pending']=None
                return respond('I am an offline-first campus tool assistant. I can find rooms, show floors, read simulated sensors/occupancy/risks/incidents, preview routes, and prepare local assistance. I cannot assess structural safety or guarantee a safe route. Try “Find room 203” or “Take me from 101 to 306.”',intent,values,provider=provider)
            if request.context.ui_mode=='admin' and intent in {'assistance','start_session','end_session'}:
                return respond('The administrator assistant is read-only. Use the existing management interface for persistent actions.','unsupported',values)
            if values.get('location_id') in self.tools.rooms:context['referenced_room']=values['location_id']
            if values.get('floor_id'):context['selected_floor']=values['floor_id']
            if intent=='normal_route':
                values.setdefault('source',context.get('current_location'))
                if not values.get('destination') and values.get('location_id') and not values.get('_explicit_current'):values['destination']=values['location_id']
            if intent in {'emergency_route','start_session'}:
                values.setdefault('source',values.get('location_id') or context.get('current_location'))
            if intent=='explain_route':
                previous=context.get('route')
                if previous and previous['kind']=='emergency':values={**previous['parameters'],**values}
                else:values.setdefault('source',context.get('current_location'))
            if intent in {'sensor_readings','room_information','find_room','assistance'}:
                if not values.get('location_id') and not values.get('floor_id'):values['location_id']=context.get('current_location') if intent=='assistance' else context.get('referenced_room')
            if intent=='sensor_readings' and not values.get('location_id') and not values.get('floor_id'):values['floor_id']=context.get('selected_floor')
            if intent=='assistance':
                values.setdefault('requirement','Step-free evacuation assistance' if values.get('profile')=='step_free' else 'Evacuation assistance')
            if intent=='end_session':
                if not context.get('evacuation_session'):return respond('There is no assistant-started session in this conversation. Use End Emergency Session for sessions started in the main interface.','end_session')
                params={};result=None;response_text='End the persistent evacuation session started in this conversation?'
            else:
                required=REQUIRED.get(intent,[])
                if intent=='sensor_readings' and not values.get('location_id') and not values.get('floor_id'):required=['location_id']
                missing=[key for key in required if not values.get(key)]
                if missing:
                    state['pending']={'intent':intent,'values':values,'missing':missing}
                    return respond(QUESTIONS[missing[0]],intent,values,clarification={'required':missing,'question':QUESTIONS[missing[0]]})
                state['pending']=None
                name=INTENT_TOOL[intent]
                try:
                    args=arguments(values).model_dump(exclude_none=True)
                    params={k:v for k,v in args.items() if k in REGISTRY[name].schema.model_fields}
                    result=await self.tools.execute(name,params)
                    response_text=result['text']
                except (ValueError,HTTPException,RouteUnavailableError) as error:
                    return respond('I could not complete that request: '+str(getattr(error,'detail',error)),intent,values,actions=[{'type':'clear_route','payload':{}}] if intent in {'normal_route','emergency_route','explain_route'} else [])
                except (sqlite3.Error,TimeoutError):
                    return respond('Current application data is unavailable. Please retry when the application connection recovers.',intent,values,actions=[{'type':'clear_route','payload':{}}] if intent in {'normal_route','emergency_route','explain_route'} else [])
                if intent=='normal_route':
                    context['destination']=params['destination'];context['referenced_room']=params['destination']
                    context['route']={'kind':'normal','parameters':params}
                if intent in {'emergency_route','explain_route'}:context['route']={'kind':'emergency','parameters':params}
            if intent in {'assistance','start_session','end_session'}:
                token=secrets.token_urlsafe(32)
                state['confirmation']={'kind':intent,'parameters':params,'token':token,'expires':monotonic()+120,'mode':request.context.ui_mode}
                return respond(response_text,intent,values,result=result,actions=result['actions'] if result else [],confirmation=confirmation_view(state['confirmation']),provider=provider)
            return respond(response_text,intent,values,result=result,actions=result['actions'],provider=provider)
