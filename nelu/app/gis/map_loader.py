"""Synthetic GIS map generation.

NeLu's MVP does not pull a live OpenStreetMap extract (spec section 8
recommends OSMnx for a production build). Instead this module generates a
structurally realistic road network, buildings, population grid, hospitals
and rescue stations directly in a local projected coordinate system
(meters), which is the correct order of operations per section 7.1: all
downstream distance/area computations happen in this projected space, and
latitude/longitude is only derived once, at the edge, for map display.

This is a SIMULATION data source, not a real OSM/road survey -- see
CLAUDE.md section 24.
"""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np

# Reference origin used only to project the synthetic local grid onto
# real-world latitude/longitude for display purposes (a flood-prone
# riverside district, illustrative of Central Vietnam / Da Nang terrain).
REF_LAT = 16.047
REF_LON = 108.206
METERS_PER_DEG_LAT = 111_320.0


def local_to_latlon(x: float, y: float) -> tuple[float, float]:
    """Equirectangular approximation, valid for areas of a few km."""
    lat = REF_LAT + y / METERS_PER_DEG_LAT
    meters_per_deg_lon = METERS_PER_DEG_LAT * np.cos(np.radians(REF_LAT))
    lon = REF_LON + x / meters_per_deg_lon
    return lat, lon


def latlon_to_local(lat: float, lon: float) -> tuple[float, float]:
    y = (lat - REF_LAT) * METERS_PER_DEG_LAT
    meters_per_deg_lon = METERS_PER_DEG_LAT * np.cos(np.radians(REF_LAT))
    x = (lon - REF_LON) * meters_per_deg_lon
    return x, y


DEFAULT_SPEED_KMH = {
    "primary": 50.0,
    "secondary": 35.0,
    "residential": 20.0,
}


@dataclass
class GisWorld:
    graph: nx.Graph
    buildings: list[tuple[float, float]]
    population_grid: np.ndarray  # same shape as flood raster, people per cell
    hospitals: list[tuple[float, float]]
    rescue_stations: list[tuple[float, float]]
    width: float
    height: float
    cell_size: float


def build_road_network(
    width: float,
    height: float,
    rng: np.random.Generator,
    block_size: float = 350.0,
    drop_edge_prob: float = 0.12,
    jitter: float = 40.0,
) -> nx.Graph:
    """Build a synthetic but structurally realistic street grid.

    A regular grid is generated first (Manhattan-style blocks, as in most
    Vietnamese urban districts), then perturbed and thinned to avoid a
    perfectly artificial lattice: node positions are jittered and a
    fraction of edges are dropped (representing dead ends / canals /
    non-throughgoing alleys).
    """
    n_cols = max(2, int(width // block_size) + 1)
    n_rows = max(2, int(height // block_size) + 1)

    graph = nx.Graph()
    node_id = 0
    grid_to_id: dict[tuple[int, int], int] = {}
    for row in range(n_rows):
        for col in range(n_cols):
            x = col * block_size + rng.uniform(-jitter, jitter)
            y = row * block_size + rng.uniform(-jitter, jitter)
            x = float(np.clip(x, 0, width))
            y = float(np.clip(y, 0, height))
            graph.add_node(node_id, x=x, y=y)
            grid_to_id[(row, col)] = node_id
            node_id += 1

    def road_class(row: int, col: int) -> str:
        if row % 4 == 0 or col % 4 == 0:
            return "primary"
        if row % 2 == 0 or col % 2 == 0:
            return "secondary"
        return "residential"

    for row in range(n_rows):
        for col in range(n_cols):
            u = grid_to_id[(row, col)]
            neighbors = []
            if col + 1 < n_cols:
                neighbors.append((row, col + 1))
            if row + 1 < n_rows:
                neighbors.append((row + 1, col))
            for nr, nc in neighbors:
                if rng.random() < drop_edge_prob:
                    continue
                v = grid_to_id[(nr, nc)]
                ux, uy = graph.nodes[u]["x"], graph.nodes[u]["y"]
                vx, vy = graph.nodes[v]["x"], graph.nodes[v]["y"]
                length = float(np.hypot(vx - ux, vy - uy))
                cls = road_class(min(row, nr), min(col, nc))
                speed = DEFAULT_SPEED_KMH[cls]
                travel_time = length / (speed * 1000.0 / 3600.0)
                graph.add_edge(
                    u,
                    v,
                    length=length,
                    speed=speed,
                    road_class=cls,
                    travel_time=travel_time,
                    flood_depth=0.0,
                    flood_risk=0.0,
                    blocked=False,
                    dynamic_cost=travel_time,
                )

    # Guarantee connectivity: stitch any disconnected components together.
    if not nx.is_connected(graph):
        components = list(nx.connected_components(graph))
        for comp_a, comp_b in zip(components, components[1:]):
            u = next(iter(comp_a))
            v = next(iter(comp_b))
            ux, uy = graph.nodes[u]["x"], graph.nodes[u]["y"]
            vx, vy = graph.nodes[v]["x"], graph.nodes[v]["y"]
            length = float(np.hypot(vx - ux, vy - uy))
            speed = DEFAULT_SPEED_KMH["secondary"]
            travel_time = length / (speed * 1000.0 / 3600.0)
            graph.add_edge(
                u, v, length=length, speed=speed, road_class="secondary",
                travel_time=travel_time, flood_depth=0.0, flood_risk=0.0,
                blocked=False, dynamic_cost=travel_time,
            )

    return graph


def build_world(
    width: float,
    height: float,
    rng: np.random.Generator,
    cell_size: float = 100.0,
    num_buildings: int = 400,
    num_hospitals: int = 4,
    num_rescue_stations: int = 6,
) -> GisWorld:
    graph = build_road_network(width, height, rng)

    buildings = [
        (float(rng.uniform(0, width)), float(rng.uniform(0, height)))
        for _ in range(num_buildings)
    ]

    n_cols = int(width // cell_size)
    n_rows = int(height // cell_size)
    # Population density decays with distance from the low-lying riverside
    # (y=0) since dense informal housing tends to cluster near waterways
    # in flood-prone Vietnamese districts -- a modeling assumption, not
    # measured census data.
    yy, xx = np.mgrid[0:n_rows, 0:n_cols]
    base_density = np.exp(-yy / (n_rows * 0.6)) * 80.0
    noise = rng.normal(0, 8, size=base_density.shape)
    population_grid = np.clip(base_density + noise, 0, None)

    # Hospitals / rescue stations preferentially sited on higher ground
    # (larger y, away from the river source at y=0).
    hospitals = [
        (float(rng.uniform(0, width)), float(rng.uniform(height * 0.5, height)))
        for _ in range(num_hospitals)
    ]
    rescue_stations = [
        (float(rng.uniform(0, width)), float(rng.uniform(height * 0.3, height)))
        for _ in range(num_rescue_stations)
    ]

    return GisWorld(
        graph=graph,
        buildings=buildings,
        population_grid=population_grid,
        hospitals=hospitals,
        rescue_stations=rescue_stations,
        width=width,
        height=height,
        cell_size=cell_size,
    )
