"""A* interactive routing (spec section 10).

f(n) = g(n) + h(n), where g(n) is the accumulated dynamic_cost and h(n) is
a straight-line-distance-over-max-speed estimate. Because dynamic_cost is
always >= travel_time (flood penalties only ever multiply it up, spec
section 9.3) and h(n) is a lower bound on travel_time, h is admissible and
A* remains optimal.
"""

from __future__ import annotations

import networkx as nx

from app.gis.spatial_analysis import euclidean_distance
from app.routing.graph import RouteSummary, node_position, summarize_path

MAX_SPEED_KMH = 50.0
MAX_SPEED_MS = MAX_SPEED_KMH * 1000.0 / 3600.0


def _heuristic(graph: nx.Graph, u: int, target: int) -> float:
    return euclidean_distance(node_position(graph, u), node_position(graph, target)) / MAX_SPEED_MS


def shortest_path_astar(
    graph: nx.Graph, source: int, target: int, weight: str = "dynamic_cost"
) -> RouteSummary | None:
    try:
        path = nx.astar_path(
            graph, source, target,
            heuristic=lambda u, v: _heuristic(graph, u, target),
            weight=weight,
        )
    except nx.NetworkXNoPath:
        return None
    return summarize_path(graph, path)
