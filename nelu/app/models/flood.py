"""Flood field data model: a synthetic water-depth raster over a local
metric grid, plus the polygons derived from it (spec section G4 / 12)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from shapely.geometry import MultiPolygon, Polygon


@dataclass
class FloodField:
    """Water-depth raster expressed in local ENU meters.

    ``depth`` is a 2D array of meters, indexed [row, col], where row grows
    with northing (y) and col grows with easting (x). ``x_edges``/``y_edges``
    give the cell boundaries so raster cells can be converted to polygons.
    """

    depth: np.ndarray
    x_edges: np.ndarray
    y_edges: np.ndarray
    cell_size: float

    def mask(self, threshold: float = 0.05) -> np.ndarray:
        return self.depth >= threshold

    def depth_at(self, x: float, y: float) -> float:
        col = int(np.clip(x / self.cell_size, 0, self.depth.shape[1] - 1))
        row = int(np.clip(y / self.cell_size, 0, self.depth.shape[0] - 1))
        return float(self.depth[row, col])

    def to_polygon(self, threshold: float = 0.05) -> Polygon | MultiPolygon | None:
        """Union flooded raster cells into a single (multi)polygon."""
        flooded_rows, flooded_cols = np.where(self.mask(threshold))
        if len(flooded_rows) == 0:
            return None
        cells = []
        for row, col in zip(flooded_rows, flooded_cols):
            x0, x1 = self.x_edges[col], self.x_edges[col + 1]
            y0, y1 = self.y_edges[row], self.y_edges[row + 1]
            cells.append(Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))
        from shapely.ops import unary_union

        return unary_union(cells)
