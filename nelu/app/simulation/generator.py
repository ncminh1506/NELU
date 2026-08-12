"""Synthetic SOS event generation, weighted by population and flood exposure."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import numpy as np

from app.gis.map_loader import GisWorld, local_to_latlon
from app.gis.spatial_analysis import nearest_point, sample_weighted_location
from app.models.flood import FloodField
from app.models.sos import SOSEvent
from app.simulation.scenario import Scenario


def _sample_location(world: GisWorld, flood: FloodField, rng: np.random.Generator) -> tuple[float, float]:
    """Sample an (x, y) weighted by population density and flood exposure.

    Flooded, populated cells are more likely to produce an SOS -- this is a
    modeling choice (not measured behaviour), consistent with the synthetic
    nature of the whole generator (spec section 24).
    """
    weights = world.population_grid * (1.0 + 2.0 * np.clip(flood.depth, 0, 2))
    return sample_weighted_location(weights, world.cell_size, world.width, world.height, rng)


def _sample_communication_status(
    scenario: Scenario, rng: np.random.Generator
) -> str:
    if scenario.internet_available:
        probs = {"online": 0.75, "mesh_only": 0.20, "offline": 0.05}
    else:
        probs = {"online": 0.0, "mesh_only": 0.65, "offline": 0.35}
    return str(rng.choice(list(probs.keys()), p=list(probs.values())))


def generate_sos_events(
    scenario: Scenario,
    world: GisWorld,
    flood: FloodField,
    flood_block_threshold: float,
    rng: np.random.Generator,
    base_time: datetime | None = None,
) -> list[SOSEvent]:
    base_time = base_time or datetime(2026, 8, 12, 6, 0, 0)
    events: list[SOSEvent] = []

    for i in range(scenario.num_sos):
        x, y = _sample_location(world, flood, rng)
        depth = max(0.0, flood.depth_at(x, y) + rng.normal(0, 0.03))

        people_count = int(rng.integers(1, 7))
        children = int(rng.binomial(people_count, 0.18))
        elderly = int(rng.binomial(max(people_count - children, 0), 0.2))

        severity_factor = 1.0 + 0.6 * scenario.flood_severity
        waiting_time = float(np.clip(rng.exponential(1.0 * severity_factor), 0, 12))
        battery = float(np.clip(rng.uniform(15, 100) - waiting_time * rng.uniform(2, 6), 2, 100))

        comm_status = _sample_communication_status(scenario, rng)

        _, dist_to_rescue = nearest_point((x, y), world.rescue_stations)
        flood_risk = float(np.clip(depth / max(flood_block_threshold, 1e-6), 0, 1))
        lat, lon = local_to_latlon(x, y)

        events.append(
            SOSEvent(
                id=str(uuid.uuid4())[:8],
                latitude=lat,
                longitude=lon,
                timestamp=base_time + timedelta(minutes=float(rng.uniform(0, 180))),
                people_count=people_count,
                children=children,
                elderly=elderly,
                water_depth=round(depth, 3),
                waiting_time=round(waiting_time, 2),
                battery=round(battery, 1),
                communication_status=comm_status,
                flood_risk=flood_risk,
                distance_to_rescue=round(dist_to_rescue, 1),
            )
        )
    return events
