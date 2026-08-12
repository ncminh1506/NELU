"""AI-assisted emergency triage (spec section G3 / 11).

Two layers, per section 11.2:
  1. A deterministic rule-based baseline (this module) -- always available,
     fully explainable, and the source of weak-supervision labels used to
     train the ML models in ``train.py``.
  2. Supervised classifiers (Logistic Regression / Random Forest / XGBoost)
     that learn to approximate triage decisions from the feature vector,
     so they can eventually be recalibrated against real outcome data.

Per section 11.3, the model only produces a decision-support signal
(``priority_score`` / ``priority_class``); it never issues the final
rescue decision itself.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from app.models.sos import SOSEvent

PRIORITY_CLASSES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]

_COMM_URGENCY = {"offline": 1.0, "mesh_only": 0.5, "online": 0.0}


@dataclass
class TriageResult:
    score: float
    priority_class: str


def _classify(score: float) -> str:
    if score >= 0.75:
        return "CRITICAL"
    if score >= 0.50:
        return "HIGH"
    if score >= 0.25:
        return "MEDIUM"
    return "LOW"


def rule_based_priority(sos: SOSEvent) -> TriageResult:
    """Deterministic weighted-sum rule engine, score in [0, 1]."""
    depth_score = np.clip(sos.water_depth / 1.0, 0, 1)
    vulnerable_ratio = (sos.children + sos.elderly) / max(sos.people_count, 1)
    vulnerable_score = np.clip(vulnerable_ratio, 0, 1)
    wait_score = np.clip(sos.waiting_time / 6.0, 0, 1)  # hours, saturates at 6h
    battery_score = np.clip(1.0 - sos.battery / 100.0, 0, 1)
    comm_score = _COMM_URGENCY.get(sos.communication_status, 0.5)
    flood_risk_score = np.clip(sos.flood_risk, 0, 1)

    score = (
        0.30 * depth_score
        + 0.20 * vulnerable_score
        + 0.15 * wait_score
        + 0.10 * battery_score
        + 0.15 * comm_score
        + 0.10 * flood_risk_score
    )
    score = float(np.clip(score, 0, 1))
    return TriageResult(score=score, priority_class=_classify(score))


def label_to_index(label: str) -> int:
    return PRIORITY_CLASSES.index(label)


def index_to_label(idx: int) -> str:
    return PRIORITY_CLASSES[idx]
