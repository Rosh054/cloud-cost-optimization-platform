"""Tests for metric parsing."""

from cost_platform.parsers.metric_parser import (
    parse_ec2_cpu_metrics,
    parse_lambda_metrics,
    parse_rds_cpu_metrics,
)


def test_parse_ec2_cpu_metrics():
    dps = [{"Average": 2.5, "Maximum": 8.0}, {"Average": 3.0, "Maximum": 6.0}]
    result = parse_ec2_cpu_metrics("i-123", dps, 7)
    assert result["resource_id"] == "i-123"
    assert result["avg_cpu_percent"] == 2.75
    assert result["max_cpu_percent"] == 8.0


def test_parse_rds_cpu_metrics():
    dps = [{"Average": 5.0}, {"Average": 7.0}]
    result = parse_rds_cpu_metrics("my-db", dps, 7)
    assert result["resource_type"] == "rds"
    assert result["avg_cpu_percent"] == 6.0


def test_parse_lambda_metrics():
    inv = [{"Sum": 100}, {"Sum": 200}]
    err = [{"Sum": 1}, {"Sum": 2}]
    dur = [{"Average": 100.0}, {"Average": 200.0}]
    result = parse_lambda_metrics("my-fn", inv, err, dur)
    assert result["invocations"] == 300
    assert result["errors"] == 3
    assert result["avg_duration_ms"] == 150.0
