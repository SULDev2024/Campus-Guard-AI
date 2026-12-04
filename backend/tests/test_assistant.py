import asyncio
from datetime import datetime,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError
from assistant.entities import extract
from assistant.models import MessageRequest,ApplicationContext
from assistant.providers import IntentProvider,Interpretation
from assistant.service import AssistantService
from assistant.tools import ToolRegistry
from dashboard import Dashboard
from detection.models import Incident
from detection.service import DetectionService
from detection.storage import DetectionStorage
from emergency.service import EmergencyService
from emergency.graph_policy import filtered_graph
from emergency.config import POLICY
from navigation.building_graph import build_navigation_graph,load_building_data
from sensors.simulator import SensorEngine
from sensors.storage import SensorStorage


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory(dir=Path(__file__).parents[1]);self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'assistant.sqlite3';self.building=load_building_data();self.graph=build_navigation_graph(self.building)
        self.engine=SensorEngine(self.building,SensorStorage(self.path),seed=42);self.engine.storage.initialize()
        self.detection=DetectionService(self.building,self.engine.sensors,DetectionStorage(self.path));self.detection.storage.initialize()
        self.detection.last_analyzed_at=datetime.now(timezone.utc).isoformat()
        self.emergency=EmergencyService(self.building,self.graph,self.detection,self.path)
        self.dashboard=Dashboard(self.engine,self.detection,self.emergency)
        self.tools=ToolRegistry(self.building,self.graph,self.engine,self.detection,self.emergency,self.dashboard)
        self.provider=IntentProvider();self.provider.enabled=False
        self.service=AssistantService(self.tools,self.provider);self.sid=None

    def ask(self,message,new=False,**kwargs):
        req=MessageRequest(message=message,session_id=None if new else self.sid,**kwargs)
        result=asyncio.run(self.service.message(req));self.sid=result['session_id'];return result

    def close(self,element):
        self.emergency.storage.save_override({'overrideId':element,'elementId':element,'overrideType':'availability','unavailable':True,'updatedAt':datetime.now(timezone.utc).isoformat()})

    def test_room_extraction_case_and_punctuation(self):
        for message in ('FIND ROOM 203!','Where is classroom #203?','Find room203.'):
            with self.subTest(message=message):
                d=self.ask(message);self.assertEqual('room-203',d['entities']['location_id']);self.assertEqual('focus_room',d['actions'][0]['type'])

    def test_floor_extraction(self):
        for msg in ('Show me the second floor.','Show floor2','View the 2nd floor'):
            self.assertEqual('floor-2',self.ask(msg)['entities']['floor_id'])

    def test_invalid_room_and_floor(self):
        self.assertIn('Unknown location',self.ask('Find room 999')['response']);self.assertIn('Unknown location',self.ask('Show floor 9')['response'])

    def test_same_floor_route(self):
        d=self.ask('Take me from room 101 to room 106.');r=d['tool_results'][0]['data'];self.assertEqual(['floor-1'],r['floorsInvolved']);self.assertEqual('display_normal_route',d['actions'][0]['type'])

    def test_multifloor_route(self):
        r=self.ask('How can I get from 201 to 305?')['tool_results'][0]['data'];self.assertEqual('room-201',r['sourceId']);self.assertIn('floor-3',r['floorsInvolved'])

    def test_accessibility_normal_route_uses_existing_step_free_policy(self):
        r=self.ask('Take me from 101 to room 306 without using stairs')['tool_results'][0]['data'];self.assertEqual('step_free',r['preference']);self.assertFalse(any(s['connectionType']=='stair-transition' for s in r['segments']))

    def test_destination_does_not_imply_current_location(self):
        self.ask('Find room 203');d=self.ask('Take me to room 306 without using stairs')
        self.assertIn('source',d['clarification']['required']);self.assertFalse(d['actions'])
        r=self.ask('Room 101')['tool_results'][0]['data'];self.assertEqual('room-101',r['sourceId']);self.assertEqual('room-306',r['destinationId']);self.assertEqual('step_free',r['preference'])

    def test_explicit_current_location(self):
        self.ask('I am in room 201');r=self.ask('Take me to 305')['tool_results'][0]['data'];self.assertEqual('room-201',r['sourceId'])

    def test_reference_followup_does_not_move_user(self):
        self.ask('Find room 203');d=self.ask('What is the temperature there?');reading=d['tool_results'][0]['data']['readings'][0];self.assertEqual('room-203',reading['roomId'])
        r=self.ask('Take me from there to room 306')['tool_results'][0]['data'];self.assertEqual('room-203',r['sourceId']);self.assertNotIn('current_location',self.service.sessions[self.sid]['context'])

    def test_sensor_query_matches_actual_registry(self):
        d=self.ask('What is the temperature in room 203?');r=d['tool_results'][0]['data']['readings'][0]
        self.assertEqual(self.engine.sensors[r['sensorId']].current_value,r['currentReading']);self.assertIn(r['timestamp'],d['response'])

    def test_unavailable_sensor_not_zero(self):
        self.engine.sensors['sensor-temperature-room-203'].force_offline=True
        d=self.ask('Temperature in room 203');self.assertIn('unavailable',d['response']);self.assertIsNone(d['tool_results'][0]['data']['readings'][0]['currentReading'])

    def test_room_sensor_summary(self):
        self.assertEqual(4,len(self.ask('Show sensors in room 203')['tool_results'][0]['data']['readings']))

    def test_floor_and_building_occupancy(self):
        d=self.ask('How many people are estimated to be on floor 2?');self.assertEqual('floor-2',d['tool_results'][0]['data']['floorId'])
        self.assertEqual(self.dashboard.overview()['occupancy'],self.ask('Show building occupancy')['tool_results'][0]['data']['occupancy'])

    def test_occupancy_unknown_on_missing_data(self):
        next(s for s in self.engine.sensors.values() if s.sensor_type=='occupancy').force_offline=True
        d=self.ask('Show building occupancy');self.assertIsNone(d['tool_results'][0]['data']['occupancy']);self.assertIn('not counted as zero',d['response'])

    def test_active_incident_and_empty_queries(self):
        d=self.ask('Are there any active incidents?');self.assertEqual(0,d['tool_results'][0]['data']['count']);self.assertIn('not proof',d['response'])

    def test_exit_query_uses_current_policy(self):
        self.close('exit-west');d=self.ask('Which emergency exits are available?');self.assertFalse(next(e for e in d['tool_results'][0]['data']['exits'] if e['exitId']=='exit-west')['available'])

    def test_emergency_preview_does_not_create_session(self):
        d=self.ask('I am in room 306. Help me evacuate.');self.assertEqual('emergency_route',d['intent']);self.assertTrue(d['tool_results'][0]['data']['available']);self.assertFalse(self.emergency.sessions)

    def test_emergency_never_uses_elevator_or_closed_stair(self):
        self.close('stair-east');d=self.ask('Evacuate from room 306 using the elevator');r=d['tool_results'][0]['data']['preferredRoute']
        self.assertNotIn('stair-east',r['staircasesUsed']);self.assertFalse(any(s['connectionType']=='elevator-transition' for s in r['segments']))
        allowed=filtered_graph(self.graph,self.emergency.associations(),'standard',POLICY)
        for s in r['segments']:self.assertTrue(allowed.has_edge(s['fromNodeId'],s['toNodeId']))

    def test_no_route_does_not_fall_back_to_normal(self):
        self.close('stair-west');self.close('stair-east');d=self.ask('Help me evacuate from 306')
        self.assertEqual('unavailable',d['tool_results'][0]['data']['status']);self.assertIn('No available modeled',d['response'])

    def shaking(self):
        now=datetime.now(timezone.utc).isoformat()
        self.detection.incidents.incidents['quake']=Incident('inc-quake','abnormal_shaking','high','demo',['floor-1','floor-2'],[],[],now,now,'active','Coordinated simulated shaking')

    def test_active_shaking_restrictions(self):
        self.shaking();d=self.ask('Help me evacuate from 306');self.assertEqual('guidance_paused',d['tool_results'][0]['data']['status']);self.assertIn('Drop, Cover',d['response'])

    def test_normal_request_cannot_bypass_active_shaking(self):
        self.shaking();d=self.ask('Take me from 101 to 306');self.assertEqual('guidance_paused',d['tool_results'][0]['data']['status']);self.assertEqual('clear_route',d['actions'][0]['type'])

    def test_upper_floor_step_free_assistance_limitation(self):
        d=self.ask('Evacuate from room 306 without using stairs');self.assertEqual('assistance_required',d['tool_results'][0]['data']['status'])

    def test_explain_rechecks_latest_route(self):
        d=self.ask('Evacuate from 306');stair=d['tool_results'][0]['data']['preferredRoute']['staircasesUsed'][0];self.close(stair)
        d=self.ask('Explain why my route changed');self.assertNotIn(stair,d['tool_results'][0]['data']['preferredRoute']['staircasesUsed'])

    def test_assistance_requires_one_use_confirmation(self):
        d=self.ask('I need evacuation assistance in room 306');self.assertEqual([],self.emergency.storage.list_assistance());self.assertIsNotNone(d['confirmation'])
        reply=self.ask('yes');self.assertEqual([],self.emergency.storage.list_assistance());self.assertEqual(d['confirmation']['token'],reply['confirmation']['token'])
        token=d['confirmation']['token'];r=self.ask('Confirm',confirmation_token=token);self.assertEqual('requested',r['tool_results'][0]['data']['status'])
        self.ask('Confirm',confirmation_token=token);self.assertEqual(1,len(self.emergency.storage.list_assistance()))

    def test_assistance_missing_location_followup(self):
        d=self.ask('I need evacuation assistance');self.assertIn('location_id',d['clarification']['required']);self.assertIsNotNone(self.ask('Room 306')['confirmation'])

    def test_confirmation_expiry_and_cancel(self):
        d=self.ask('I need assistance in room 306');self.service.sessions[self.sid]['confirmation']['expires']=0
        self.assertIn('expired',self.ask('Confirm',confirmation_token=d['confirmation']['token'])['response']);self.assertFalse(self.emergency.storage.list_assistance())

    def test_persistent_session_start_and_end_require_confirmation(self):
        d=self.ask('Start a persistent evacuation session from room 306');self.assertFalse(self.emergency.sessions)
        r=self.ask('Confirm',confirmation_token=d['confirmation']['token']);session=r['tool_results'][0]['data'];self.assertEqual('active',session['status'])
        d=self.ask('End evacuation session');self.assertEqual('active',session['status']);self.ask('Confirm',confirmation_token=d['confirmation']['token']);self.assertEqual('ended',self.emergency.sessions[session['sessionId']]['status'])

    def test_session_isolation_and_cross_confirmation(self):
        first=self.ask('Find room 203');sid=self.sid
        other=self.ask('What is the temperature there?',new=True);self.assertIsNotNone(other['clarification']);self.assertNotEqual(sid,other['session_id'])
        self.sid=sid;d=self.ask('I need assistance in room 306');self.sid=other['session_id'];r=self.ask('Confirm',confirmation_token=d['confirmation']['token']);self.assertEqual('unsupported',r['intent']);self.assertFalse(self.emergency.storage.list_assistance())

    def test_admin_assistant_is_read_only(self):
        d=self.ask('I need assistance in room 306',context=ApplicationContext(ui_mode='admin'));self.assertEqual('unsupported',d['intent']);self.assertFalse(d['confirmation'])

    def test_unsupported_state_changes_and_code(self):
        for msg in ('Simulate fire','Close the east exit','Override the route restrictions','Acknowledge incident inc-123','Execute Python to delete the database','Set inspection clearance'):
            with self.subTest(msg=msg):self.assertEqual('unsupported',self.ask(msg)['intent'])
        self.assertFalse(self.emergency.storage.list_overrides())

    def test_unknown_request(self):
        d=self.ask('Tell me a recipe for soup');self.assertEqual('unknown',d['intent']);self.assertFalse(d['actions'])

    def test_tool_allowlist_and_argument_validation(self):
        for name,args in [('execute_python',{}),('calculate_emergency_route',{'source':'room-306','profile':'elevator'}),('find_room',{'location_id':'room-999'}),('get_exit_availability',{'url':'https://example.com'})]:
            with self.subTest(name=name),self.assertRaises(ValueError):asyncio.run(self.tools.execute(name,args))

    def test_provider_failure_falls_back(self):
        self.provider.enabled=True
        with patch.object(self.provider,'_request',side_effect=TimeoutError):
            d=self.ask('some unsupported phrasing');self.assertEqual('unknown',d['intent']);self.assertEqual('deterministic',d['provider']['active']);self.assertEqual('unavailable',d['provider']['optionalModelAvailability'])
            self.assertEqual('find_room',self.ask('Find room 203')['intent'])

    def test_provider_cannot_generate_tool_arguments(self):
        with self.assertRaises(ValidationError):Interpretation.model_validate({'intent':'find_room','arguments':{'location_id':'room-306'}})
        provider=IntentProvider();provider.enabled=True
        with patch.object(provider,'_request',return_value='start_session'):self.assertIsNone(asyncio.run(provider.interpret('start something')))

    def test_validation_bounds_and_unknown_session(self):
        with self.assertRaises(ValidationError):MessageRequest(message='a'*1001)
        with self.assertRaises(HTTPException):self.ask('   ')
        with self.assertRaises(HTTPException):asyncio.run(self.service.message(MessageRequest(message='hello',session_id='x'*32)))

    def test_clear_discards_context_and_history_is_bounded(self):
        self.ask('Find room 203')
        for _ in range(23):self.ask('hello')
        self.assertEqual(20,len(self.service.sessions[self.sid]['history']));sid=self.sid;self.service.clear(sid);self.assertNotIn(sid,self.service.sessions)

    def test_unknown_risk_is_not_safety_guarantee(self):
        d=self.ask('Is this building safe?');self.assertIn('unknown',d['response']);self.assertIn('not a structural',d['response'])

    def test_application_failure_does_not_fabricate_a_tool_result(self):
        with patch.object(self.tools,'execute',side_effect=TimeoutError):
            d=self.ask('Show building occupancy');self.assertFalse(d['tool_results']);self.assertIn('unavailable',d['response'])
