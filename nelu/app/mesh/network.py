"""Mesh network topology (spec section 14).

Nodes are smartphones (and one or more gateway devices, e.g. a rescue-boat
mobile gateway / data mule). Two nodes are connected iff their distance is
within ``communication_range``. Gateway nodes drift slowly (a data-mule
patrol pattern); regular nodes jitter in place, approximating people
holding phones rather than vehicles in transit.
"""

from __future__ import annotations

import networkx as nx
import numpy as np

from app.models.node import MeshNode


class MeshNetwork:
    def __init__(
        self,
        nodes: list[MeshNode],
        communication_range: float,
        width: float,
        height: float,
        rng: np.random.Generator,
    ) -> None:
        self.nodes = {n.id: n for n in nodes}
        self.communication_range = communication_range
        self.width = width
        self.height = height
        self.rng = rng

    def gateways(self) -> list[int]:
        return [n.id for n in self.nodes.values() if n.gateway]

    def step_mobility(self, regular_jitter: float = 8.0, gateway_speed: float = 25.0) -> None:
        for node in self.nodes.values():
            if not node.online:
                continue
            if node.gateway:
                dx, dy = self.rng.uniform(-gateway_speed, gateway_speed, size=2)
            else:
                dx, dy = self.rng.uniform(-regular_jitter, regular_jitter, size=2)
            node.x = float(np.clip(node.x + dx, 0, self.width))
            node.y = float(np.clip(node.y + dy, 0, self.height))

    def connectivity_graph(self) -> nx.Graph:
        graph = nx.Graph()
        online_nodes = [n for n in self.nodes.values() if n.online]
        for n in online_nodes:
            graph.add_node(n.id)
        for i, a in enumerate(online_nodes):
            for b in online_nodes[i + 1 :]:
                dist = float(np.hypot(a.x - b.x, a.y - b.y))
                if dist <= self.communication_range:
                    graph.add_edge(a.id, b.id, distance=dist)
        return graph

    def drain_battery(self, node_id: int, amount: float) -> None:
        node = self.nodes[node_id]
        node.battery = max(0.0, node.battery - amount)
        if node.battery <= 0.0:
            node.online = False
