"""Intersect the road network with a flood field (spec sections 7.2, 8, 9)."""

from __future__ import annotations

import networkx as nx

from app.models.flood import FloodField


def apply_flood_to_network(
    graph: nx.Graph,
    flood: FloodField,
    block_threshold: float,
) -> None:
    """Sample flood depth along each edge and write it back onto the graph.

    Depth for an edge is taken as the maximum of the two endpoint depths --
    a conservative choice (a road is only as passable as its worst point).
    """
    for u, v, data in graph.edges(data=True):
        ux, uy = graph.nodes[u]["x"], graph.nodes[u]["y"]
        vx, vy = graph.nodes[v]["x"], graph.nodes[v]["y"]
        depth = max(flood.depth_at(ux, uy), flood.depth_at(vx, vy))
        data["flood_depth"] = depth
        data["flood_risk"] = min(depth / max(block_threshold, 1e-6), 1.0)
        data["blocked"] = depth >= block_threshold
