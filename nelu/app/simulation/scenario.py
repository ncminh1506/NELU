"""Disaster scenario definitions (spec section 15)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    key: str
    name: str
    description: str
    flood_severity: float          # 0 = no flood, 1 = design event, >1 = extreme
    internet_available: bool
    num_sos: int
    mesh_offline_node_ratio: float  # fraction of phones already dead/out of range at t=0
    mesh_packet_loss_multiplier: float


SCENARIOS: dict[str, Scenario] = {
    "A": Scenario(
        key="A", name="Normal",
        description="No flood, normal internet, normal traffic.",
        flood_severity=0.0, internet_available=True,
        num_sos=15, mesh_offline_node_ratio=0.05, mesh_packet_loss_multiplier=1.0,
    ),
    "B": Scenario(
        key="B", name="Urban Flood",
        description="Flood present, some roads blocked, internet still available.",
        flood_severity=0.6, internet_available=True,
        num_sos=45, mesh_offline_node_ratio=0.10, mesh_packet_loss_multiplier=1.2,
    ),
    "C": Scenario(
        key="C", name="Disaster + Network Failure",
        description="Flood, road blockage, internet unavailable, mesh relay enabled.",
        flood_severity=1.0, internet_available=False,
        num_sos=80, mesh_offline_node_ratio=0.25, mesh_packet_loss_multiplier=1.8,
    ),
    "D": Scenario(
        key="D", name="Severe Disaster",
        description="Large flood, many SOS, many nodes offline, multiple disconnected areas.",
        flood_severity=1.6, internet_available=False,
        num_sos=140, mesh_offline_node_ratio=0.45, mesh_packet_loss_multiplier=2.5,
    ),
}
