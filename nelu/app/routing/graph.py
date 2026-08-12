"""Road graph helpers shared by the routing solvers."""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx


def node_position(graph: nx.Graph, node: int) -> tuple[float, float]:
    data = graph.nodes[node]
    return data["x"], data["y"]


@dataclass
class RouteSummary:
    path: list[int]
    length_m: float
    travel_time_s: float
    dynamic_cost: float
    max_flood_risk: float
    blocked_edges: int


def summarize_path(graph: nx.Graph, path: list[int]) -> RouteSummary:
    length_m = 0.0
    travel_time_s = 0.0
    dynamic_cost = 0.0
    max_flood_risk = 0.0
    blocked_edges = 0
    for u, v in zip(path[:-1], path[1:]):
        data = graph.edges[u, v]
        length_m += data["length"]
        travel_time_s += data["travel_time"]
        dynamic_cost += data["dynamic_cost"]
        max_flood_risk = max(max_flood_risk, data.get("flood_risk", 0.0))
        if data.get("blocked"):
            blocked_edges += 1
    return RouteSummary(
        path=path,
        length_m=length_m,
        travel_time_s=travel_time_s,
        dynamic_cost=dynamic_cost,
        max_flood_risk=max_flood_risk,
        blocked_edges=blocked_edges,
    )
