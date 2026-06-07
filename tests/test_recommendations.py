"""Tests for recommendation engine."""

import json
from pathlib import Path

from cost_platform.config import Config, Thresholds
from cost_platform.recommendations.engine import (
    RecommendationEngine,
    validate_recommendation_schema,
)

ROOT = Path(__file__).resolve().parents[1]


def _load_sample(name: str) -> dict:
    with (ROOT / "sample_data" / name).open() as f:
        return json.load(f)


def test_idle_ec2_detection():
    metrics = _load_sample("metrics.json")
    engine = RecommendationEngine(Config(thresholds=Thresholds(ec2_idle_cpu_percent=5.0)))
    recs = engine._idle_ec2(metrics)
    idle_ids = {r.resource_id for r in recs}
    assert "i-0a1b2c3d4e5f67890" in idle_ids
    assert "i-0fedcba9876543210" not in idle_ids


def test_underutilized_rds_detection():
    metrics = _load_sample("metrics.json")
    engine = RecommendationEngine(Config(thresholds=Thresholds(rds_underutil_cpu_percent=10.0)))
    recs = engine._underutilized_rds(metrics)
    db_ids = {r.resource_id for r in recs}
    assert "prod-analytics-db" in db_ids
    assert "staging-api-db" not in db_ids


def test_unattached_ebs_detection():
    resources = _load_sample("resources.json")
    engine = RecommendationEngine(Config())
    recs = engine._unattached_ebs(resources)
    vol_ids = {r.resource_id for r in recs}
    assert "vol-0abc123def456789" in vol_ids
    assert "vol-0fed987654321cba" not in vol_ids


def test_cost_spike_detection():
    cost = _load_sample("cost.json")
    engine = RecommendationEngine(Config(thresholds=Thresholds(cost_spike_percent=50.0)))
    recs = engine._cost_spikes(cost)
    assert any("EC2" in r.resource_id or "Compute" in r.resource_id for r in recs)


def test_recommendation_output_schema():
    cost = _load_sample("cost.json")
    metrics = _load_sample("metrics.json")
    resources = _load_sample("resources.json")
    engine = RecommendationEngine(Config())
    recs = engine.generate(cost, metrics, resources)
    assert len(recs) > 0
    for rec in recs:
        d = rec.to_dict()
        assert validate_recommendation_schema(d)
        assert d["savings_type"] in ("estimated", "manual_review_required")


def test_top_spend_services():
    cost = _load_sample("cost.json")
    engine = RecommendationEngine(Config())
    recs = engine._top_spend_services(cost)
    assert len(recs) <= 3
    assert all(r.service == "CostExplorer" for r in recs)
