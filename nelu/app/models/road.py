"""Road edge data model (spec section 8)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RoadEdge:
    source: int
    target: int
    length: float          # meters
    speed: float            # km/h
    travel_time: float      # seconds
    flood_depth: float = 0.0     # meters
    flood_risk: float = 0.0      # 0..1
    blocked: bool = False
    dynamic_cost: float = 0.0
