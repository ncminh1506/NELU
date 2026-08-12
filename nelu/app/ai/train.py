"""Train and compare ML triage models against the rule-based baseline.

IMPORTANT (spec section 24 honesty rule): labels come from the
deterministic rule engine (weak supervision), not from real rescue
outcomes -- there is no such dataset available yet. These models
therefore measure "can a classifier reproduce the rule engine's decisions
from raw features", not "does this model triage victims correctly in the
real world". Treat all reported metrics accordingly.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from app.ai.features import build_feature_matrix
from app.ai.triage import PRIORITY_CLASSES, label_to_index, rule_based_priority
from app.models.sos import SOSEvent


@dataclass
class TrainedModel:
    name: str
    model: Any
    X_test: np.ndarray = field(repr=False)
    y_test: np.ndarray = field(repr=False)
    y_pred: np.ndarray = field(repr=False)
    y_proba: np.ndarray | None = field(default=None, repr=False)


def build_training_table(events: list[SOSEvent]) -> tuple[np.ndarray, np.ndarray]:
    X = build_feature_matrix(events)
    y = np.array([label_to_index(rule_based_priority(e).priority_class) for e in events])
    return X, y


def train_and_compare(events: list[SOSEvent], seed: int) -> dict[str, TrainedModel]:
    X, y = build_training_table(events)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=seed, stratify=y if len(set(y)) > 1 else None
    )

    candidates = {
        "logistic_regression": make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=1000, random_state=seed)
        ),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=seed),
        "xgboost": XGBClassifier(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.1,
            objective="multi:softprob",
            num_class=len(PRIORITY_CLASSES),
            eval_metric="mlogloss",
            random_state=seed,
        ),
    }

    results: dict[str, TrainedModel] = {}
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test) if hasattr(model, "predict_proba") else None
        results[name] = TrainedModel(
            name=name, model=model, X_test=X_test, y_test=y_test, y_pred=y_pred, y_proba=y_proba
        )
    return results
