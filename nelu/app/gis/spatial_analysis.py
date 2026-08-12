"""Core spatial operations (spec section 7.2).

All operations here work in the local projected meter space established
by ``gis.map_loader`` -- per section 7.1, distances/areas must never be
computed directly from raw latitude/longitude.
"""

from __future__ import annotations

import networkx as nx
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.base import BaseGeometry


def point_in_polygon(point: tuple[float, float], polygon: BaseGeometry | None) -> bool:
    """Is a point (e.g. an SOS location) inside a flood polygon?"""
    if polygon is None or polygon.is_empty:
        return False
    return polygon.contains(Point(point)) or polygon.touches(Point(point))


def road_intersects_flood(
    edge_coords: tuple[tuple[float, float], tuple[float, float]],
    polygon: BaseGeometry | None,
) -> bool:
    """Road ∩ Flood Area."""
    if polygon is None or polygon.is_empty:
        return False
    line = LineString(edge_coords)
    return line.intersects(polygon)


def nearest_point(
    origin: tuple[float, float], candidates: list[tuple[float, float]]
) -> tuple[int, float]:
    """SOS -> nearest rescue station. Returns (index, distance_m)."""
    if not candidates:
        raise ValueError("candidates must not be empty")
    origin_arr = np.array(origin)
    dists = [float(np.linalg.norm(origin_arr - np.array(c))) for c in candidates]
    idx = int(np.argmin(dists))
    return idx, dists[idx]

def euclidean_distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return float(np.hypot(a[0] - b[0], a[1] - b[1]))


def danger_buffer(point: tuple[float, float], radius_m: float) -> Polygon:
    """SOS -> danger radius buffer polygon."""
    return Point(point).buffer(radius_m)


def sample_weighted_location(
    weights: np.ndarray, cell_size: float, width: float, height: float, rng: np.random.Generator
) -> tuple[float, float]:
    """Sample an (x, y) point with probability proportional to a raster
    weight grid (e.g. population density), used both for SOS generation
    and for placing mesh phone nodes realistically (people cluster where
    people live, not uniformly across the whole area)."""
    flat = weights.flatten()
    total = flat.sum()
    if total <= 0:
        idx = rng.integers(0, flat.size)
    else:
        idx = rng.choice(flat.size, p=flat / total)
    row, col = np.unravel_index(idx, weights.shape)
    x = col * cell_size + rng.uniform(0, cell_size)
    y = row * cell_size + rng.uniform(0, cell_size)
    return float(np.clip(x, 0, width)), float(np.clip(y, 0, height))


def nearest_graph_node(graph: nx.Graph, point: tuple[float, float]) -> int:
    """Snap an arbitrary (x, y) point to the closest road network node."""
    best_node, best_dist = None, float("inf")
    for node, data in graph.nodes(data=True):
        dist = euclidean_distance(point, (data["x"], data["y"]))
        if dist < best_dist:
            best_node, best_dist = node, dist
    return best_node
