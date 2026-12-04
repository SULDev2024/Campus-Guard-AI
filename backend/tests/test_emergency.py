from __future__ import annotations

import json
import asyncio
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from emergency.service import EmergencyService
from emergency.hazard_mapper import map_hazards
from emergency.router import calculate_emergency_route
from navigation.building_graph import build_navigation_graph


ROOT = Path(__file__).resolve().parents[2]
BUILDING = json.loads((ROOT / "frontend/src/data/building.json").read_text(encoding="utf-8"))


class EmergencyRoutingTests(unittest.TestCase):
    def setUp(self):
        self.graph = build_navigation_graph(BUILDING)
        self.baseline_nodes = set(self.graph.nodes)
        self.baseline_edges = {frozenset(edge) for edge in self.graph.edges}
        self.risks = {room["id"]: {"riskLevel": "normal", "dataQuality": "good"}
                      for floor in BUILDING["floors"] for room in floor["rooms"]}
        self.risks.update({floor["corridor"]["id"]: {"riskLevel": "normal", "dataQuality": "good"} for floor in BUILDING["floors"]})

    def associations(self, incidents=(), unavailable=()):
        return map_hazards(self.graph, BUILDING, list(incidents), self.risks, set(unavailable))

    def route(self, source="room-306", associations=None, profile="standard"):
        return calculate_emergency_route(self.graph, source, BUILDING, associations or self.associations(), profile)

    def test_multifloor_route_selects_exit_and_only_uses_graph_edges(self):
        result = self.route()
        self.assertEqual("available", result["status"])
        route = result["preferredRoute"]
        self.assertIn(route["destinationId"], {x["id"] for x in BUILDING["emergencyExits"]})
        for segment in route["segments"]:
            self.assertTrue(self.graph.has_edge(segment["fromNodeId"], segment["toNodeId"]))
        self.assertTrue(any(s["connectionType"] == "stair-transition" for s in route["segments"]))

    def test_incident_room_fire_excludes_affected_edges_without_mutating_normal_graph(self):
        incident = {"incidentId": "fire-1", "incidentType": "potential_fire", "severity": "critical",
                    "status": "active", "affectedLocationIds": ["room-306"], "lastUpdatedAt": "now"}
        associations = self.associations([incident])
        affected = [x for x in associations if x["associatedLocationId"] == "room-306"]
        self.assertTrue(affected)
        self.assertTrue(all(not x["available"] for x in affected))
        self.assertEqual(self.baseline_nodes, set(self.graph.nodes))
        self.assertEqual(self.baseline_edges, {frozenset(edge) for edge in self.graph.edges})

    def test_stair_override_and_both_exit_overrides(self):
        one = self.route(associations=self.associations(unavailable=["stair-west"]))
        self.assertEqual("available", one["status"])
        self.assertTrue(all(s.get("elementId") != "stair-west" for s in one["preferredRoute"]["segments"]))
        both_exits = self.associations(unavailable=["exit-west", "exit-east"])
        result = self.route(associations=both_exits)
        self.assertEqual("unavailable", result["status"])

    def test_each_exit_closure_selects_the_other_exit_and_both_stairs_close_all_routes(self):
        for exit_id, remaining in (("exit-west", "exit-east"), ("exit-east", "exit-west")):
            with self.subTest(exit_id=exit_id):
                result = self.route(associations=self.associations(unavailable=[exit_id]))
                self.assertEqual("available", result["status"])
                self.assertEqual(remaining, result["selectedExit"])
        both_stairs = self.route(associations=self.associations(unavailable=["stair-west", "stair-east"]))
        self.assertEqual("unavailable", both_stairs["status"])

    def test_elevators_are_excluded_and_step_free_upper_floor_requires_assistance(self):
        result = self.route()
        self.assertFalse(any(s["connectionType"] == "elevator-transition" for s in result["preferredRoute"]["segments"]))
        result = self.route(profile="step_free")
        self.assertEqual("assistance_required", result["status"])

    def test_ground_floor_step_free_route_is_supported(self):
        result = self.route("room-106", profile="step_free")
        self.assertEqual("available", result["status"])
        self.assertFalse(any(s["connectionType"] == "stair-transition" for s in result["preferredRoute"]["segments"]))

    def test_active_shaking_pauses_guidance(self):
        result = calculate_emergency_route(self.graph, "room-306", BUILDING, self.associations(), shaking_active=True)
        self.assertEqual("guidance_paused", result["status"])

    def test_unknown_risk_is_explicitly_penalized(self):
        result = self.route(associations=[])
        self.assertEqual("available", result["status"])
        self.assertTrue(result["preferredRoute"]["dataQualityLimitations"])

    def test_api_sessions_invalidation_assistance_and_sqlite(self):
        class Incidents:
            def list(self, active_only=False): return []
        class Detection:
            incidents = Incidents()
            current = {"locations": {}}
        with TemporaryDirectory() as temp:
            path = Path(temp) / "emergency.sqlite3"
            service = EmergencyService(BUILDING, self.graph, Detection(), path)
            result = service.route("room-306")
            session = {"sessionId": "evac-test", "currentLocationId": "room-306", "accessibilityProfile": "standard",
                       "route": result["preferredRoute"], "routeStatus": result["status"], "routeVersion": 1,
                       "updatedAt": "now", "status": "active"}
            service.sessions[session["sessionId"]] = session
            service.storage.save_session(session)
            used_stairs = next(segment["elementId"] for segment in session["route"]["segments"] if segment["connectionType"] == "stair-transition")
            service.storage.save_override({"overrideId": "override-test", "elementId": used_stairs,
                                           "unavailable": True, "overrideType": "availability", "updatedAt": "now"})
            asyncio.run(service.refresh_sessions("stair_closed"))
            refreshed = service.sessions[session["sessionId"]]
            self.assertEqual(2, refreshed["routeVersion"])
            self.assertNotEqual(used_stairs, next(segment["elementId"] for segment in refreshed["route"]["segments"] if segment["connectionType"] == "stair-transition"))
            self.assertTrue(refreshed["invalidatedReason"])
            reloaded = EmergencyService(BUILDING, self.graph, Detection(), path)
            self.assertIn(session["sessionId"], reloaded.sessions)
            request = {"requestId": "assist-test", "locationId": "room-306", "requirement": "Mobility support",
                       "message": "Please assist", "status": "requested", "createdAt": "now", "updatedAt": "now"}
            reloaded.storage.save_assistance(request)
            request["status"] = "acknowledged"; request["updatedAt"] = "later"; reloaded.storage.save_assistance(request)
            request["status"] = "resolved"; request["updatedAt"] = "latest"; reloaded.storage.save_assistance(request)
            self.assertEqual("resolved", reloaded.storage.list_assistance()[0]["status"])


if __name__ == "__main__":
    unittest.main()

