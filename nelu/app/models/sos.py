"""SOS event data model (spec section G2)."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any


@dataclass
class SOSEvent:
    id: str
    latitude: float
    longitude: float
    timestamp: datetime
    people_count: int
    children: int
    elderly: int
    water_depth: float
    waiting_time: float
    battery: float
    communication_status: str  # "online" | "mesh_only" | "offline"

    # Derived fields populated during the simulation pipeline (not raw
    # user input, kept separate from the base SOS payload).
    flood_risk: float = 0.0
    distance_to_rescue: float = 0.0
    priority_score: float | None = None
    priority_class: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["timestamp"] = self.timestamp.isoformat()
        return data
