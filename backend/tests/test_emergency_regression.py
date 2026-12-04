import asyncio
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from fastapi import HTTPException
from pydantic import ValidationError
from detection.models import Incident
from emergency.service import EmergencyService, RouteRequest, SessionRequest, OverrideRequest, LocationRequest, AssistanceRequest
from emergency.graph_policy import filtered_graph
from emergency.config import POLICY
from navigation.building_graph import build_navigation_graph, load_building_data


class EmergencyRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(dir=Path(__file__).parents[1])
        self.addCleanup(self.temp.cleanup)
        self.building = load_building_data()
        self.graph = build_navigation_graph(self.building)
        self.incidents = []
        manager = SimpleNamespace(list=lambda active_only=False: [i for i in self.incidents if not active_only or i.status != 'resolved'])
        self.detection = SimpleNamespace(incidents=manager, current={'locations': {}})
        self.service = EmergencyService(self.building, self.graph, self.detection, Path(self.temp.name)/'test.db')
        self.api = {r.path: r.endpoint for r in self.service.make_router().routes if 'POST' in r.methods or r.path not in {'/api/emergency/assistance'}}

    def call(self, suffix, *args):
        return asyncio.run(self.api['/api/emergency'+suffix](*args))

    def test_api_validation(self):
        for args in ({'source': ''}, {'source':'room-306','accessibility_profile':'wheelchair'}):
            with self.assertRaises(ValidationError): RouteRequest(**args)
        with self.assertRaises(HTTPException): self.call('/route', RouteRequest(source='unknown'))
        with self.assertRaises(HTTPException): self.call('/sessions/{session_id}', 'missing')
        with self.assertRaises(HTTPException): self.call('/overrides', OverrideRequest(element_id='fake'))

    def test_invariant_all_locations_profiles_and_closures(self):
        baseline = list(self.graph.edges(data=True))
        for closed in ([], ['stair-west'], ['stair-east'], ['exit-west'], ['exit-east'], ['stair-west','stair-east'], ['exit-west','exit-east']):
            self.service.storage.clear_overrides()
            for element in closed: self.call('/overrides', OverrideRequest(element_id=element))
            for source in ('room-106','room-206','room-306'):
                for profile in ('standard','limited_mobility','step_free','assistance_required'):
                    result = self.service.route(source, profile)
                    allowed = filtered_graph(self.graph, self.service.associations(), profile, POLICY)
                    for route in [result.get('preferredRoute'), *result.get('alternativeRoutes', [])]:
                        if not route: continue
                        for segment in route['segments']:
                            self.assertTrue(allowed.has_edge(segment['fromNodeId'],segment['toNodeId']))
                            self.assertNotEqual('elevator-transition', segment['connectionType'])
        self.assertEqual(baseline, list(self.graph.edges(data=True)))

    def test_stable_versions_and_immediate_invalidation_event(self):
        async def run():
            session = await self.api['/api/emergency/sessions'](SessionRequest(source='room-306'))
            ws = object(); queue = asyncio.Queue(maxsize=16)
            self.service.clients[ws] = queue; self.service.subscriptions[ws] = session['sessionId']
            await self.service.refresh_sessions()
            self.assertEqual(1, session['routeVersion'])
            used = session['route']['staircasesUsed'][0]
            await self.api['/api/emergency/overrides'](OverrideRequest(element_id=used))
            self.assertEqual('route_invalidated', (await queue.get())['type'])
            event = await queue.get()
            self.assertEqual('route_update', event['type']); self.assertEqual(2, event['routeVersion'])
            self.assertNotIn(used, session['route']['staircasesUsed'])
        asyncio.run(run())

    def test_location_update_and_ended_session(self):
        s = self.call('/sessions', SessionRequest(source='room-306'))
        result = self.call('/sessions/{session_id}/location', s['sessionId'], LocationRequest(location_id='room-106'))
        self.assertEqual('room-106', result['route']['sourceId'])
        self.call('/sessions/{session_id}/end', s['sessionId'])
        with self.assertRaises(HTTPException): self.call('/sessions/{session_id}/location', s['sessionId'], LocationRequest(location_id='room-206'))

    def test_sensor_loss_blocks_start_and_does_not_claim_fire(self):
        self.detection.current['locations']['room-306'] = SimpleNamespace(to_dict=lambda: {'riskLevel':'unknown','dataQuality':'unavailable'})
        result = self.service.route('room-306')
        self.assertFalse(result['available'])
        self.assertFalse(any(a['supportingIncidentId'] for a in self.service.associations()))

    def test_post_shaking_restored_history_requires_clearance(self):
        self.incidents.append(Incident('quake','abnormal_shaking','high','demo',['floor-1','floor-2'],[],[], '2026-01-01', '2026-01-01', 'resolved','Simulated shaking'))
        self.assertEqual('post_shaking_assessment_required', self.service.route('room-306')['status'])
        self.call('/overrides/post-shaking-clearance')
        self.assertEqual('available', self.service.route('room-306')['status'])

    def test_assistance_lifecycle_and_persistence(self):
        request = self.call('/assistance', AssistanceRequest(location_id='room-306', requirement='Step-free'))
        self.assertTrue(request['simulationOnly'])
        for action, status in [('acknowledge','acknowledged'),('resolve','resolved')]:
            item = self.call('/assistance/{request_id}/{action}', request['requestId'], action)
            self.assertEqual(status, item['status'])
        self.assertEqual('resolved', self.service.storage.list_assistance()[0]['status'])

    def test_congestion_changes_cost_and_override_replaces_previous_input(self):
        first = self.service.route('room-306')['preferredRoute']
        element = first['staircasesUsed'][0]
        self.call('/overrides', OverrideRequest(element_id=element, override_type='congestion', congestion=1))
        routes = self.service.route('room-306')
        self.assertTrue(any(r['congestionPenaltyM'] > 0 for r in [routes['preferredRoute'], *routes['alternativeRoutes']]))
        self.call('/overrides', OverrideRequest(element_id=element))
        self.call('/overrides', OverrideRequest(element_id=element, unavailable=False))
        self.assertEqual(2, len(self.service.storage.list_overrides()))

    def test_bounded_queue_preserves_latest_and_session_privacy(self):
        async def run():
            ws = object(); q = asyncio.Queue(maxsize=1)
            self.service.clients[ws] = q; self.service.subscriptions[ws] = 'mine'
            await self.service.broadcast({'type':'route_update','sessionId':'other'})
            self.assertTrue(q.empty())
            for v in range(3): await self.service.broadcast({'type':'route_update','sessionId':'mine','version':v})
            self.assertEqual(2,(await q.get())['version'])
        asyncio.run(run())
