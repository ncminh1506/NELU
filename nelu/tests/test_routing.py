import networkx as nx
import pytest

from app.config.settings import FloodConfig
from app.routing.astar import shortest_path_astar
from app.routing.dijkstra import shortest_path_dijkstra
from app.routing.dynamic_cost import apply_dynamic_costs, calculate_dynamic_edge_cost


def _line_graph() -> nx.Graph:
    """0 -- 1 -- 2 -- 3, a straight line with unit-length edges."""
    g = nx.Graph()
    for i, (x, y) in enumerate([(0, 0), (100, 0), (200, 0), (300, 0)]):
        g.add_node(i, x=x, y=y)
    for u, v in [(0, 1), (1, 2), (2, 3)]:
        g.add_edge(u, v, length=100.0, speed=36.0, travel_time=10.0,
                   flood_depth=0.0, flood_risk=0.0, blocked=False, dynamic_cost=10.0)
    return g


def test_shortest_path():
    g = _line_graph()
    result = shortest_path_dijkstra(g, 0, 3)
    assert result is not None
    assert result.path == [0, 1, 2, 3]
    assert result.length_m == pytest.approx(300.0)


def test_blocked_edge():
    g = _line_graph()
    config = FloodConfig()
    g.edges[1, 2]["flood_depth"] = 1.0  # above high_depth -> blocked
    apply_dynamic_costs(g, config, block_threshold=0.5)
    assert g.edges[1, 2]["blocked"] is True
    assert g.edges[1, 2]["dynamic_cost"] == config.blocked_penalty


def test_dynamic_cost():
    config = FloodConfig()
    dry = calculate_dynamic_edge_cost(travel_time=10.0, flood_depth=0.0, config=config)
    minor = calculate_dynamic_edge_cost(travel_time=10.0, flood_depth=0.15, config=config)
    moderate = calculate_dynamic_edge_cost(travel_time=10.0, flood_depth=0.35, config=config)
    assert dry == pytest.approx(10.0)
    assert minor > dry
    assert moderate > minor


def test_no_available_route():
    g = _line_graph()
    config = FloodConfig()
    g.edges[1, 2]["flood_depth"] = 1.0
    apply_dynamic_costs(g, config, block_threshold=0.5)
    g.remove_edge(1, 2)  # fully impassable, no alternate link exists
    assert shortest_path_dijkstra(g, 0, 3) is None
    assert shortest_path_astar(g, 0, 3) is None
