"""Experiment metrics aggregation and persistence (spec sections 16, 25)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import networkx as nx

from app.routing.astar import shortest_path_astar
from app.routing.dijkstra import shortest_path_dijkstra


@dataclass
class RoutingRunMetrics:
    route_length_m: float | None
    travel_time_s: float | None
    flood_risk: float | None
    blocked_edges: int | None
    routing_time_ms: float
    route_found: bool


def run_routing_case(
    graph: nx.Graph, source: int, target: int, algorithm: str = "astar"
) -> RoutingRunMetrics:
    solver = shortest_path_astar if algorithm == "astar" else shortest_path_dijkstra
    start = time.perf_counter()
    summary = solver(graph, source, target)
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    if summary is None:
        return RoutingRunMetrics(None, None, None, None, elapsed_ms, False)

    return RoutingRunMetrics(
        route_length_m=summary.length_m,
        travel_time_s=summary.travel_time_s,
        flood_risk=summary.max_flood_risk,
        blocked_edges=summary.blocked_edges,
        routing_time_ms=elapsed_ms,
        route_found=True,
    )


def save_experiment(output_dir: Path, payload: dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "metrics.json", "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, default=str)
