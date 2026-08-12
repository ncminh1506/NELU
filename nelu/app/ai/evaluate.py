"""Triage model evaluation metrics (spec section 16 -- AI metrics)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from app.ai.train import TrainedModel


@dataclass
class TriageMetrics:
    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: float | None


def evaluate_model(trained: TrainedModel) -> TriageMetrics:
    y_test, y_pred = trained.y_test, trained.y_pred
    roc_auc = None
    if trained.y_proba is not None and len(set(y_test)) > 1:
        try:
            roc_auc = float(
                roc_auc_score(y_test, trained.y_proba, multi_class="ovr", average="macro")
            )
        except ValueError:
            roc_auc = None

    return TriageMetrics(
        accuracy=float(accuracy_score(y_test, y_pred)),
        precision=float(precision_score(y_test, y_pred, average="macro", zero_division=0)),
        recall=float(recall_score(y_test, y_pred, average="macro", zero_division=0)),
        f1=float(f1_score(y_test, y_pred, average="macro", zero_division=0)),
        roc_auc=roc_auc,
    )


def evaluate_all(models: dict[str, TrainedModel]) -> dict[str, TriageMetrics]:
    return {name: evaluate_model(m) for name, m in models.items()}
