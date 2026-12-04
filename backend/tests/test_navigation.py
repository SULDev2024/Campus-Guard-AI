from __future__ import annotations

import unittest

import networkx as nx

from navigation.building_graph import build_navigation_graph, load_building_data
from navigation.router import (
    InvalidLocationError,
    RouteUnavailableError,
    calculate_route,
)


BUILDING = load_building_data()
GRAPH = build_navigation_graph(BUILDING)


class NavigationGraphTests(unittest.TestCase):
    def test_all_eighteen_classrooms_are_reachable(self) -> None:
        reachable = nx.node_connected_component(GRAPH, "room-101")
        rooms = [room["id"] for floor in BUILDING["floors"] for room in floor["rooms"]]
        self.assertEqual(len(rooms), 18)
        self.assertTrue(set(rooms).issubset(reachable))

    def test_existing_classroom_door_gaps_are_clear(self) -> None:
        for floor in BUILDING["floors"]:
            for room in floor["rooms"]:
                north = room["door"]["wall"] == "north"
                wall_z = floor["corridor"]["z"] + floor["corridor"]["depth"] if north else floor["corridor"]["z"]
                center_x = room["position"]["x"] - room["dimensions"]["width"] / 2 + room["door"]["offset"]
                crossing_walls = [
                    wall for wall in floor["walls"]
                    if abs(wall["from"]["z"] - wall_z) < 1e-6
                    and abs(wall["to"]["z"] - wall_z) < 1e-6
                    and min(wall["from"]["x"], wall["to"]["x"]) <= center_x <= max(wall["from"]["x"], wall["to"]["x"])
                ]
                self.assertEqual(crossing_walls, [], room["id"])

    def test_stair_and_elevator_coordinates_align_across_floors(self) -> None:
        for stair in BUILDING["stairs"]:
            coordinates = [
                GRAPH.nodes[f"{stair['id']}-{floor_id}-landing"]["coordinates"]
                for floor_id in stair["connectsFloors"]
            ]
            self.assertEqual(len({(point["x"], point["z"]) for point in coordinates}), 1)
        lift_points = [
            GRAPH.nodes[f"{BUILDING['elevator']['id']}-{floor_id}-entrance"]["coordinates"]
            for floor_id in BUILDING["elevator"]["connectsFloors"]
        ]
        self.assertEqual(len({(point["x"], point["z"]) for point in lift_points}), 1)

    def test_emergency_exits_are_open_at_floor_plate_edges(self) -> None:
        floor = next(item for item in BUILDING["floors"] if item["id"] == "floor-1")
        for exit_item in BUILDING["emergencyExits"]:
            x = exit_item["position"]["x"]
            self.assertIn(x, (floor["floorPlate"]["x"], floor["floorPlate"]["x"] + floor["floorPlate"]["width"]))
            self.assertEqual(exit_item["opening"]["type"], "open-perimeter")
            self.assertGreaterEqual(exit_item["opening"]["clearWidth"], 1.8)
            outer_walls = [wall for wall in floor["walls"] if abs(wall["from"]["x"] - x) < 1e-6 and abs(wall["to"]["x"] - x) < 1e-6]
            self.assertEqual(outer_walls, [])


class RouteCalculationTests(unittest.TestCase):
    def route(self, source: str, destination: str, preference: str = "shortest") -> dict:
        return calculate_route(GRAPH, source, destination, preference)

    def test_same_floor_route(self) -> None:
        route = self.route("room-101", "room-103")
        self.assertEqual(route["floorsInvolved"], ["floor-1"])
        self.assertGreater(route["totalWalkingDistanceM"], 0)

    def test_adjacent_floor_route(self) -> None:
        route = self.route("room-101", "room-201", "stairs")
        self.assertEqual(len(route["floorTransitions"]), 1)
        self.assertEqual(route["floorTransitions"][0]["connectionType"], "stairs")

    def test_floor_one_to_floor_three_stairs_only(self) -> None:
        route = self.route("room-101", "room-306", "stairs")
        self.assertEqual(route["floorsInvolved"], ["floor-1", "floor-2", "floor-3"])
        self.assertEqual([transition["connectionType"] for transition in route["floorTransitions"]], ["stairs", "stairs"])

    def test_step_free_route_uses_elevator_and_no_stairs(self) -> None:
        route = self.route("room-101", "room-306", "step_free")
        self.assertEqual([transition["connectionType"] for transition in route["floorTransitions"]], ["elevator", "elevator"])
        self.assertNotIn("stair-transition", [segment["connectionType"] for segment in route["segments"]])

    def test_elevator_preference_uses_elevator(self) -> None:
        route = self.route("room-101", "room-306", "elevator")
        self.assertIn("elevator", [transition["connectionType"] for transition in route["floorTransitions"]])

    def test_both_ground_floor_exits_are_reachable(self) -> None:
        for exit_id in ("exit-west", "exit-east"):
            route = self.route("room-101", exit_id)
            self.assertEqual(route["destinationId"], exit_id)

    def test_invalid_source_or_destination(self) -> None:
        with self.assertRaises(InvalidLocationError):
            self.route("unknown-room", "room-101")
        with self.assertRaises(InvalidLocationError):
            self.route("room-101", "unknown-room")

    def test_identical_start_and_destination(self) -> None:
        route = self.route("room-101", "room-101")
        self.assertEqual(route["totalWalkingDistanceM"], 0)
        self.assertEqual(route["estimatedTravelTimeSeconds"], 0)
        self.assertEqual(len(route["nodes"]), 1)

    def test_disconnected_graph_returns_no_route(self) -> None:
        elevator_edges = [edge for edge in GRAPH.edges if any("elevator-main" in node for node in edge)]
        with self.assertRaises(RouteUnavailableError):
            calculate_route(GRAPH, "room-101", "room-306", "step_free", blocked_edges=elevator_edges)

    def test_reported_distance_matches_edge_connections(self) -> None:
        route = self.route("room-101", "room-306", "stairs")
        summed = sum(GRAPH.edges[segment["fromNodeId"], segment["toNodeId"]]["walking_distance_m"] for segment in route["segments"])
        self.assertAlmostEqual(route["totalWalkingDistanceM"], round(summed, 2), places=2)
        for segment in route["segments"]:
            self.assertTrue(GRAPH.has_edge(segment["fromNodeId"], segment["toNodeId"]))


if __name__ == "__main__":
    unittest.main()
