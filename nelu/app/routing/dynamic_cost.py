"""Flood-aware edge cost model (spec section 9)."""

from __future__ import annotations

import networkx as nx

from app.config.settings import FloodConfig


def calculate_dynamic_edge_cost(
    travel_time: float,
    flood_depth: float,
    config: FloodConfig,
) -> float:
    """Base cost = travel_time, penalized by a configurable flood tier.

    Thresholds and penalty multipliers all come from ``FloodConfig`` --
    nothing here is hard-coded (spec section 9.2).
    """
    if flood_depth < config.minor_depth:
        penalty = 1.0
    elif flood_depth < config.moderate_depth:
        penalty = config.minor_penalty
    elif flood_depth < config.high_depth:
        penalty = config.moderate_penalty
    else:
        penalty = config.high_penalty

    return travel_time * penalty


def apply_dynamic_costs(graph: nx.Graph, config: FloodConfig, block_threshold: float) -> None:
    """Recompute ``dynamic_cost`` for every edge from its current flood_depth."""
    for _, _, data in graph.edges(data=True):
        if data.get("blocked") or data.get("flood_depth", 0.0) >= block_threshold:
            data["dynamic_cost"] = config.blocked_penalty
            data["blocked"] = True
        else:
            data["dynamic_cost"] = calculate_dynamic_edge_cost(
                data["travel_time"], data.get("flood_depth", 0.0), config
            )
