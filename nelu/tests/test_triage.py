from datetime import datetime

from app.ai.features import FEATURE_NAMES, build_feature_vector
from app.ai.triage import rule_based_priority
from app.models.sos import SOSEvent


def _sos(**overrides) -> SOSEvent:
    base = dict(
        id="s1", latitude=16.05, longitude=108.2, timestamp=datetime(2026, 8, 12),
        people_count=2, children=0, elderly=0, water_depth=0.1, waiting_time=0.5,
        battery=90.0, communication_status="online",
    )
    base.update(overrides)
    return SOSEvent(**base)


def test_feature_generation():
    sos = _sos(flood_risk=0.4, distance_to_rescue=250.0)
    vec = build_feature_vector(sos)
    assert vec.shape == (len(FEATURE_NAMES),)
    assert vec[FEATURE_NAMES.index("water_depth")] == 0.1


def test_priority_range():
    for depth in [0.0, 0.2, 0.5, 0.9]:
        result = rule_based_priority(_sos(water_depth=depth))
        assert 0.0 <= result.score <= 1.0


def test_classification():
    low = rule_based_priority(_sos(
        water_depth=0.0, waiting_time=0.1, battery=95, communication_status="online",
    ))
    critical = rule_based_priority(_sos(
        people_count=4, children=2, elderly=1, water_depth=1.5, waiting_time=8,
        battery=5, communication_status="offline",
    ))
    assert low.priority_class == "LOW"
    assert critical.priority_class == "CRITICAL"
    assert critical.score > low.score
