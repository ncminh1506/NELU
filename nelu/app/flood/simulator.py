"""Synthetic flood generation (spec section 12).

MVP water depth is produced from a river/coast source line plus optional
localized "cloudburst" sources, combined with distance-based decay and
smoothed noise. This is explicitly a SYNTHETIC flood, not a measured or
remote-sensed one -- see CLAUDE.md section 24. A Sentinel-1 + U-Net based
pipeline is the section 13 / Phase 7 replacement, not implemented here.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter

from app.models.flood import FloodField


def generate_synthetic_flood(
    width: float,
    height: float,
    rng: np.random.Generator,
    cell_size: float = 100.0,
    severity: float = 1.0,
    river_max_depth: float = 1.4,
    river_decay_m: float = 900.0,
    num_cloudburst_sources: int = 2,
    cloudburst_max_depth: float = 1.0,
    cloudburst_decay_m: float = 500.0,
    noise_sigma: float = 0.08,
    smooth_sigma_cells: float = 1.2,
) -> FloodField:
    """Build a water-depth raster over the world's projected extent.

    ``severity`` scales the whole field (0 = no flood, 1 = design scenario,
    >1 = extreme event) so scenario generators can dial event intensity.
    """
    n_cols = max(1, int(width // cell_size))
    n_rows = max(1, int(height // cell_size))
    x_edges = np.linspace(0, n_cols * cell_size, n_cols + 1)
    y_edges = np.linspace(0, n_rows * cell_size, n_rows + 1)

    cx = (x_edges[:-1] + x_edges[1:]) / 2
    cy = (y_edges[:-1] + y_edges[1:]) / 2
    xx, yy = np.meshgrid(cx, cy)  # shape (n_rows, n_cols)

    if severity <= 0:
        depth = np.zeros((n_rows, n_cols))
        return FloodField(depth=depth, x_edges=x_edges, y_edges=y_edges, cell_size=cell_size)

    # River / coast source along y = 0: depth decays exponentially inland.
    river_depth = river_max_depth * severity * np.exp(-yy / river_decay_m)

    # Localized cloudburst pooling sources scattered over the area.
    cloud_depth = np.zeros_like(river_depth)
    for _ in range(num_cloudburst_sources):
        sx = rng.uniform(0, width)
        sy = rng.uniform(0, height)
        dist = np.hypot(xx - sx, yy - sy)
        cloud_depth += cloudburst_max_depth * severity * np.exp(-dist / cloudburst_decay_m)

    depth = river_depth + cloud_depth
    depth += rng.normal(0, noise_sigma * severity, size=depth.shape)
    depth = gaussian_filter(depth, sigma=smooth_sigma_cells)
    depth = np.clip(depth, 0, None)

    return FloodField(depth=depth, x_edges=x_edges, y_edges=y_edges, cell_size=cell_size)
