"""Central configuration loader for NeLu simulations.

All tunable simulation parameters live in ``config.yaml`` at the project
root. Nothing in the algorithm modules should hard-code thresholds,
random seeds, or counts -- they must flow through this module instead.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"


@dataclass
class SimulationConfig:
    seed: int = 42
    num_users: int = 100
    num_nodes: int = 200
    area_width_m: float = 6000.0
    area_height_m: float = 4000.0


@dataclass
class MeshConfig:
    communication_range: float = 250.0
    packet_loss: float = 0.05
    ttl: int = 10
    step_seconds: float = 5.0
    max_steps: int = 400
    battery_drain_per_tx: float = 0.4
    battery_drain_per_rx: float = 0.1


@dataclass
class RoutingConfig:
    algorithm: str = "astar"
    flood_block_threshold: float = 0.5


@dataclass
class FloodConfig:
    minor_depth: float = 0.1
    moderate_depth: float = 0.3
    high_depth: float = 0.5
    minor_penalty: float = 1.5
    moderate_penalty: float = 4.0
    high_penalty: float = 15.0
    blocked_penalty: float = 10_000.0


@dataclass
class TriageConfig:
    model: str = "random_forest"


@dataclass
class NeluConfig:
    simulation: SimulationConfig = field(default_factory=SimulationConfig)
    mesh: MeshConfig = field(default_factory=MeshConfig)
    routing: RoutingConfig = field(default_factory=RoutingConfig)
    flood: FloodConfig = field(default_factory=FloodConfig)
    triage: TriageConfig = field(default_factory=TriageConfig)


def _build_dataclass(cls: type, data: dict[str, Any]) -> Any:
    field_names = {f for f in cls.__dataclass_fields__}
    filtered = {k: v for k, v in data.items() if k in field_names}
    return cls(**filtered)


def load_config(path: Path | str | None = None) -> NeluConfig:
    """Load NeLu simulation configuration from a YAML file."""
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(config_path, "r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}

    return NeluConfig(
        simulation=_build_dataclass(SimulationConfig, raw.get("simulation", {})),
        mesh=_build_dataclass(MeshConfig, raw.get("mesh", {})),
        routing=_build_dataclass(RoutingConfig, raw.get("routing", {})),
        flood=_build_dataclass(FloodConfig, raw.get("flood", {})),
        triage=_build_dataclass(TriageConfig, raw.get("triage", {})),
    )
