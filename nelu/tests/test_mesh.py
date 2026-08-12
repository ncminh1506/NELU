import numpy as np

from app.config.settings import MeshConfig
from app.mesh.network import MeshNetwork
from app.mesh.packet import Packet
from app.mesh.routing import receive_packet, should_forward
from app.mesh.simulation import run_mesh_simulation
from app.models.node import MeshNode


def _make_packet(**overrides) -> Packet:
    base = dict(message_id="m1", source=0, destination="gateway", created_step=0, ttl=5)
    base.update(overrides)
    return Packet(**base)


def test_packet_forwarding():
    pkt = _make_packet(ttl=3)
    assert should_forward(pkt) is True


def test_duplicate_packet():
    seen: set[str] = set()
    pkt = _make_packet()
    assert receive_packet(seen, pkt) is True
    assert receive_packet(seen, pkt) is False  # second delivery is a duplicate


def test_ttl():
    expired = _make_packet(ttl=0)
    alive = _make_packet(ttl=1)
    assert should_forward(expired) is False
    assert should_forward(alive) is True


def test_gateway_delivery():
    rng = np.random.default_rng(42)
    nodes = [
        MeshNode(id=0, x=0.0, y=0.0),
        MeshNode(id=1, x=100.0, y=0.0),
        MeshNode(id=2, x=200.0, y=0.0, gateway=True),
    ]
    network = MeshNetwork(nodes=nodes, communication_range=150.0, width=200.0, height=50.0, rng=rng)
    config = MeshConfig(communication_range=150.0, packet_loss=0.0, ttl=5, max_steps=10,
                         battery_drain_per_tx=0.1, battery_drain_per_rx=0.05)

    registry, metrics = run_mesh_simulation(network, source_nodes=[0], config=config, rng=rng)

    assert metrics.num_packets == 1
    assert metrics.delivery_rate == 1.0
    pkt = registry["sos-0-0"]
    assert pkt.delivered is True
    assert pkt.delivered_at_node == 2
    assert pkt.hop_count == 2
