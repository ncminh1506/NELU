"""Exact shortest path via Dijkstra (spec section 10)."""

from __future__ import annotations

import networkx as nx

from app.routing.graph import RouteSummary, summarize_path


def shortest_path_dijkstra(
    graph: nx.Graph, source: int, target: int, weight: str = "dynamic_cost"
) -> RouteSummary | None:
    """Returns None when no route exists (all connecting edges blocked)."""
    try:
        path = nx.dijkstra_path(graph, source, target, weight=weight)
    except nx.NetworkXNoPath:
        return None
    return summarize_path(graph, path)
