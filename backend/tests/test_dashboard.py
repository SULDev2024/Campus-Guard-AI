import asyncio
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from dashboard import Dashboard
from detection.service import DetectionService
from detection.storage import DetectionStorage
from emergency.service import EmergencyService, AssistanceRequest
from navigation.building_graph import load_building_data,build_navigation_graph
from sensors.simulator import SensorEngine
from sensors.storage import SensorStorage


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory(dir=Path(__file__).parents[1]);self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'dashboard.sqlite3';self.building=load_building_data()
        self.engine=SensorEngine(self.building,SensorStorage(self.path),seed=42);self.engine.storage.initialize()
        self.detection=DetectionService(self.building,self.engine.sensors,DetectionStorage(self.path));self.detection.storage.initialize()
        self.detection.last_analyzed_at=datetime.now(timezone.utc).isoformat()
        self.emergency=EmergencyService(self.building,build_navigation_graph(self.building),self.detection,self.path)
        self.dashboard=Dashboard(self.engine,self.detection,self.emergency)

    def test_counts_match_registry(self):
        d=self.dashboard.overview();self.assertEqual(len(self.engine.sensors),d['sensors']['total'])
        self.assertEqual(d['sensors']['total'],d['sensors']['online']+d['sensors']['offlineOrStale'])
        self.assertFalse(d['stale'])

    def test_offline_and_stale_counts(self):
        sensors=list(self.engine.sensors.values());sensors[0].force_offline=True;sensors[1].last_successful_reading='2020-01-01T00:00:00+00:00'
        self.assertEqual(2,self.dashboard.overview()['sensors']['offlineOrStale'])

    def test_missing_occupancy_is_unknown_not_zero(self):
        sensor=next(s for s in self.engine.sensors.values() if s.sensor_type=='occupancy');sensor.force_offline=True
        d=self.dashboard.overview();self.assertIsNone(d['occupancy'])
        self.assertIsNone(next(f for f in d['floors'] if f['floorId']==sensor.floor_id)['occupancy'])
        self.assertGreater(d['knownOccupancy'],0)

    def test_dynamic_floor_summaries_and_complete_occupancy(self):
        d=self.dashboard.overview();self.assertEqual({f['id'] for f in self.building['floors']},{f['floorId'] for f in d['floors']})
        self.assertEqual(sum(f['occupancy'] for f in d['floors']),d['occupancy'])
        self.assertEqual(sum(f['onlineSensors'] for f in d['floors']),d['sensors']['online'])

    def test_resolved_incidents_excluded_from_active_total(self):
        self.detection.incidents.incidents={'a':SimpleNamespace(status='active',incident_type='potential_fire',detected_at='2026-01-01',to_dict=lambda:{'floorIds':['floor-1'],'incidentType':'potential_fire','status':'active','severity':'high','affectedLocationIds':[]}),
            'b':SimpleNamespace(status='resolved',incident_type='potential_fire',detected_at='2026-01-01',to_dict=lambda:{'floorIds':['floor-1'],'incidentType':'potential_fire','status':'resolved','affectedLocationIds':[]})}
        self.assertEqual(1,self.dashboard.overview()['activeIncidents'])

    def test_exit_availability_uses_emergency_policy(self):
        self.emergency.storage.save_override({'overrideId':'x','elementId':'exit-west','overrideType':'availability','unavailable':True,'updatedAt':self.detection.last_analyzed_at})
        d=self.dashboard.overview();self.assertEqual(1,d['availableExits']);self.assertTrue(next(e for e in d['exits'] if e['exitId']=='exit-west')['blockingReason'])

    def test_empty_analytics_does_not_invent_metrics(self):
        d=self.dashboard.analytics();self.assertEqual({},d['incidentsByType']);self.assertIsNone(d['averageAcknowledgmentSeconds']);self.assertIsNone(d['averageRouteCalculationMs'])
        self.assertEqual([],d['sensorAvailability']);self.assertEqual(0,d['routeInvalidations'])

    def test_stored_availability_and_synthetic_evaluation(self):
        readings=self.engine.step();readings[0]['status']='offline';self.engine.storage.insert_batch(readings,'normal')
        d=self.dashboard.analytics();self.assertAlmostEqual(100*89/90,d['sensorAvailability'][0]['onlinePercent'],places=2)
        self.assertEqual(0.9772,d['syntheticEvaluation']['anomalyDetectionMetrics']['f1'])

    def test_assistance_resolution_recorded_and_no_pending_count(self):
        api={r.path:r.endpoint for r in self.emergency.make_router().routes if 'POST' in r.methods}
        item=asyncio.run(api['/api/emergency/assistance'](AssistanceRequest(location_id='room-306',requirement='Step-free')))
        asyncio.run(api['/api/emergency/assistance/{request_id}/{action}'](item['requestId'],'acknowledge'))
        asyncio.run(api['/api/emergency/assistance/{request_id}/{action}'](item['requestId'],'resolve'))
        events=self.dashboard.events(category='assistance')['events']
        self.assertEqual({'requested','acknowledged','resolved'},{e['action'] for e in events})
        self.assertEqual(0,self.dashboard.overview()['pendingAssistance'])

    def test_event_history_is_bounded_and_paginated(self):
        for i in range(7):self.emergency.storage.save_override({'overrideId':str(i),'elementId':'stair-west','overrideType':'availability','unavailable':True,'updatedAt':self.detection.last_analyzed_at})
        a=self.dashboard.events(2,0,'override');b=self.dashboard.events(2,2,'override')
        self.assertEqual(7,a['total']);self.assertEqual(2,len(a['events']));self.assertFalse({e['id'] for e in a['events']}&{e['id'] for e in b['events']})

    def test_stale_dashboard_explicit(self):
        self.detection.last_analyzed_at='2020-01-01T00:00:00+00:00';self.assertTrue(self.dashboard.overview()['stale'])

    def test_route_metrics_include_unavailable_versions_but_not_session_end(self):
        s={'sessionId':'test','currentLocationId':'room-306','status':'active','routeStatus':'available','routeVersion':1,'updatedAt':self.detection.last_analyzed_at,'route':{'destinationId':'exit-west','calculationTimeMs':5}}
        self.emergency.storage.save_session(s)
        s.update(routeVersion=2,route=None,routeStatus='unavailable',invalidatedReason='stair_closed');self.emergency.storage.save_session(s)
        s.update(status='ended');self.emergency.storage.save_session(s)
        d=self.dashboard.analytics();self.assertEqual(1,d['routeInvalidations']);self.assertEqual(1,d['unavailableRouteResults']);self.assertEqual(1,d['routeRecalculations']);self.assertEqual(5,d['averageRouteCalculationMs']);self.assertEqual(2,d['routeHistoryWindow'])

    def test_offline_availability_uses_observation_time_not_old_sensor_time(self):
        readings=self.engine.step();readings[0].update(timestamp='2020-01-01T00:00:00+00:00',status='offline')
        self.engine.storage.insert_batch(readings,'sensor_failure')
        data=self.dashboard.analytics()['sensorAvailability']
        self.assertEqual(1,len(data));self.assertEqual(90,data[0]['samples'])

    def test_query_bounds_in_api_contract(self):
        from fastapi import FastAPI
        app=FastAPI();app.include_router(self.dashboard.router());schema=app.openapi()
        for path in ('/api/dashboard/events','/api/dashboard/incidents','/api/dashboard/sessions'):
            limit=next(p for p in schema['paths'][path]['get']['parameters'] if p['name']=='limit')
            self.assertEqual(100,limit['schema']['maximum']);self.assertEqual(1,limit['schema']['minimum'])

    def test_pending_count_not_limited_by_request_history_page(self):
        for i in range(105):
            self.emergency.storage.save_assistance({'requestId':str(i),'locationId':'room-306','requirement':'Assistance','status':'requested','updatedAt':self.detection.last_analyzed_at})
        self.assertEqual(100,len(self.emergency.storage.list_assistance()))
        self.assertEqual(105,self.dashboard.overview()['pendingAssistance'])

    def test_active_restoration_not_hidden_by_ended_history(self):
        s={'sessionId':'active-old','currentLocationId':'room-306','status':'active','routeStatus':'unavailable','routeVersion':1,'updatedAt':'2020-01-01','route':None}
        self.emergency.storage.save_session(s)
        for i in range(101):self.emergency.storage.save_session(s|{'sessionId':str(i),'status':'ended','updatedAt':'2026-01-01'})
        self.assertNotIn('active-old',{s['sessionId'] for s in self.emergency.storage.load_sessions()})
        self.assertIn('active-old',{s['sessionId'] for s in self.emergency.storage.load_active_sessions()})
