"""Sentinel-1 SAR preprocessing pipeline -- NOT IMPLEMENTED in the MVP.

Per CLAUDE.md sections 12/13/24, real SAR-based flood mapping (orbit file
application, thermal noise removal, radiometric calibration, terrain
correction, U-Net inference) is Phase 7 work that requires real Sentinel-1
imagery and a trained model. This module is a placeholder so the intended
module boundary (``flood/simulator.py`` = synthetic, ``flood/preprocessing.py``
+ ``flood/unet.py`` = real remote sensing) exists in the codebase without
claiming a capability that has not been built.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np


def preprocess_sentinel1_scene(scene_path: Path) -> np.ndarray:
    """Would apply orbit/calibration/terrain-correction to a Sentinel-1 scene.

    Raises NotImplementedError: real SAR preprocessing is out of scope for
    the current MVP (see roadmap Phase 7). Use
    ``app.flood.simulator.generate_synthetic_flood`` for simulation.
    """
    raise NotImplementedError(
        "Sentinel-1 preprocessing is a Phase 7 roadmap item and requires "
        "real SAR imagery + orbit files; not implemented in the MVP simulator."
    )
