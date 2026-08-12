"""Store-and-forward decision logic (spec section 14 flowchart).

    receive packet -> duplicate? -> yes: drop | no: store -> TTL > 0? -> forward

Kept isolated from network topology and simulation time-stepping so each
decision can be unit tested in isolation (spec section 6.2).
"""

from __future__ import annotations

from app.mesh.packet import Packet


def receive_packet(seen_message_ids: set[str], packet: Packet) -> bool:
    """Store a packet at a node. Returns True if newly stored, False if duplicate."""
    if packet.message_id in seen_message_ids:
        return False
    seen_message_ids.add(packet.message_id)
    return True


def should_forward(packet: Packet) -> bool:
    return packet.ttl > 0
