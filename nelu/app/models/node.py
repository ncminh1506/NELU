"""Mesh network node data model (spec section 14)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MeshNode:
    id: int
    x: float
    y: float
    battery: float = 100.0
    online: bool = True
    gateway: bool = False
