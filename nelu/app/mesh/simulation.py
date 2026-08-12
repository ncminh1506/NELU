"""Discrete-time LoRa/BLE-style mesh flooding simulation (spec section 14).

Model: each node holds a buffer of received-but-not-yet-forwarded packets.
Every step, online nodes broadcast each unforwarded packet once to every
node currently within ``communication_range`` (subject to per-link
``packet_loss``); each node forwards a message at most once (a bounded
flood, the standard anti-storm rule for mesh flooding), and TTL bounds the
hop budget. A packet is delivered the first time any copy reaches a
gateway node. This is a SIMULATION of mesh behaviour at the packet/graph
level -- not an implementation of a real BLE/Wi-Fi Direct radio stack
(spec section 24).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import networkx as nx
import numpy as np

from app.config.settings import MeshConfig
from app.mesh.network import MeshNetwork
from app.mesh.packet import Packet
from app.mesh.routing import receive_packet, should_forward


@dataclass
class MeshMetrics:
    delivery_rate: float
    average_delay_s: float
    average_hops: float
    packet_loss: float
    gateway_reachability: float
    energy_consumption_pct: float
    num_packets: int


def run_mesh_simulation(
    network: MeshNetwork,
    source_nodes: list[int],
    config: MeshConfig,
    rng: np.random.Generator,
) -> tuple[dict[str, Packet], MeshMetrics]:
    initial_battery = {nid: n.battery for nid, n in network.nodes.items()}

    seen: dict[int, set[str]] = {nid: set() for nid in network.nodes}
    forwarded: dict[int, set[str]] = {nid: set() for nid in network.nodes}
    buffers: dict[int, list[Packet]] = {nid: [] for nid in network.nodes}
    registry: dict[str, Packet] = {}

    for i, src in enumerate(source_nodes):
        pkt = Packet(
            message_id=f"sos-{src}-{i}",
            source=src,
            destination="gateway",
            created_step=0,
            ttl=config.ttl,
            path=[src],
        )
        seen[src].add(pkt.message_id)
        buffers[src].append(pkt)
        registry[pkt.message_id] = pkt

    reachability_samples: list[float] = []
    gateway_ids = set(network.gateways())

    for step in range(config.max_steps):
        network.step_mobility()
        graph = network.connectivity_graph()

        if gateway_ids:
            online_non_gateway = [n for n, d in network.nodes.items() if d.online and n not in gateway_ids]
            reachable = 0
            for comp in nx.connected_components(graph):
                if comp & gateway_ids:
                    reachable += len(comp - gateway_ids)
            reachability_samples.append(reachable / len(online_non_gateway) if online_non_gateway else 0.0)

        # Newly-relayed packets are staged separately and merged into
        # ``buffers`` only after every node has been processed this step,
        # so a message can advance at most one hop per simulated step
        # regardless of node-id iteration order.
        incoming: dict[int, list[Packet]] = {nid: [] for nid in network.nodes}

        for node_id, outgoing in buffers.items():
            node = network.nodes[node_id]
            if not node.online or node_id not in graph:
                continue
            neighbors = list(graph.neighbors(node_id))
            if not neighbors:
                continue

            to_send = [p for p in outgoing if p.message_id not in forwarded[node_id] and should_forward(p)]
            if not to_send:
                continue

            network.drain_battery(node_id, config.battery_drain_per_tx)
            for pkt in to_send:
                forwarded[node_id].add(pkt.message_id)
                for neighbor_id in neighbors:
                    neighbor = network.nodes[neighbor_id]
                    if not neighbor.online:
                        continue
                    if rng.random() < config.packet_loss:
                        continue
                    network.drain_battery(neighbor_id, config.battery_drain_per_rx)
                    is_new = receive_packet(seen[neighbor_id], pkt)
                    if not is_new:
                        continue
                    relayed = replace(
                        pkt,
                        ttl=pkt.ttl - 1,
                        hop_count=pkt.hop_count + 1,
                        path=[*pkt.path, neighbor_id],
                    )
                    incoming[neighbor_id].append(relayed)

                    original = registry[pkt.message_id]
                    if neighbor_id in gateway_ids and not original.delivered:
                        original.delivered = True
                        original.delivered_step = step + 1
                        original.delivered_at_node = neighbor_id
                        original.hop_count = relayed.hop_count
                        original.path = relayed.path

        for nid, pkts in incoming.items():
            buffers[nid].extend(pkts)

    total = len(registry)
    delivered = [p for p in registry.values() if p.delivered]
    delivery_rate = len(delivered) / total if total else 0.0
    average_delay_s = (
        float(np.mean([(p.delivered_step - p.created_step) * config.step_seconds for p in delivered]))
        if delivered
        else float("nan")
    )
    average_hops = float(np.mean([p.hop_count for p in delivered])) if delivered else float("nan")
    energy_consumed = [
        initial_battery[nid] - network.nodes[nid].battery for nid in network.nodes
    ]

    metrics = MeshMetrics(
        delivery_rate=delivery_rate,
        average_delay_s=average_delay_s,
        average_hops=average_hops,
        packet_loss=1.0 - delivery_rate,
        gateway_reachability=float(np.mean(reachability_samples)) if reachability_samples else 0.0,
        energy_consumption_pct=float(np.mean(energy_consumed)) if energy_consumed else 0.0,
        num_packets=total,
    )
    return registry, metrics
