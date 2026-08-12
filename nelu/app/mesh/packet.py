"""Mesh packet data model (spec section 14 -- Packet)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Packet:
    message_id: str
    source: int
    destination: str  # "gateway" for SOS uplink traffic
    created_step: int
    ttl: int
    hop_count: int = 0
    priority: str = "MEDIUM"

    delivered: bool = False
    delivered_step: int | None = None
    delivered_at_node: int | None = None
    dropped_reason: str | None = None
    path: list[int] = field(default_factory=list)
