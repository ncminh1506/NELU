import numpy as np

from app.gis.spatial_analysis import (
    danger_buffer,
    nearest_point,
    point_in_polygon,
    road_intersects_flood,
)
from app.models.flood import FloodField


def _simple_flood_field() -> FloodField:
    depth = np.zeros((4, 4))
    depth[0:2, 0:2] = 0.8  # flooded block in the corner
    x_edges = np.linspace(0, 400, 5)
    y_edges = np.linspace(0, 400, 5)
    return FloodField(depth=depth, x_edges=x_edges, y_edges=y_edges, cell_size=100)


def test_point_in_flood():
    field = _simple_flood_field()
    polygon = field.to_polygon(threshold=0.05)
    assert point_in_polygon((50, 50), polygon) is True
    assert point_in_polygon((350, 350), polygon) is False


def test_road_intersection():
    field = _simple_flood_field()
    polygon = field.to_polygon(threshold=0.05)
    crossing_edge = ((-50, 50), (450, 50))
    dry_edge = ((350, 350), (390, 390))
    assert road_intersects_flood(crossing_edge, polygon) is True
    assert road_intersects_flood(dry_edge, polygon) is False


def test_nearest_rescue():
    stations = [(0.0, 0.0), (100.0, 0.0), (500.0, 500.0)]
    idx, dist = nearest_point((90.0, 0.0), stations)
    assert idx == 1
    assert dist == 10.0
    buffer_poly = danger_buffer((0.0, 0.0), 25.0)
    assert buffer_poly.area > 0
