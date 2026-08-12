"""Feature engineering for AI triage (spec section 11.1).

Only the derived, decision-relevant fields are exposed to the model --
free-text notes or any other unnecessary raw user information are
deliberately excluded.
"""

from __future__ import annotations

import numpy as np

from app.models.sos import SOSEvent

FEATURE_NAMES = [
    "people_count",
    "children",
    "elderly",
    "water_depth",
    "waiting_time",
    "battery",
    "distance_to_rescue",
    "communication_status",
    "flood_risk",
]

_COMM_STATUS_ENCODING = {"online": 2, "mesh_only": 1, "offline": 0}


def build_feature_vector(sos: SOSEvent) -> np.ndarray:
    return np.array(
        [
            sos.people_count,
            sos.children,
            sos.elderly,
            sos.water_depth,
            sos.waiting_time,
            sos.battery,
            sos.distance_to_rescue,
            _COMM_STATUS_ENCODING.get(sos.communication_status, 0),
            sos.flood_risk,
        ],
        dtype=float,
    )


def build_feature_matrix(events: list[SOSEvent]) -> np.ndarray:
    return np.vstack([build_feature_vector(e) for e in events]) if events else np.empty((0, len(FEATURE_NAMES)))
