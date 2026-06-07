"""Tests for cost parsing."""

import json
from pathlib import Path

from cost_platform.parsers.cost_parser import (
    aggregate_daily_totals,
    compute_month_to_date,
    parse_cost_explorer_response,
    parse_daily_costs,
)

SAMPLE = Path(__file__).resolve().parents[1] / "sample_data" / "cost.json"


def test_parse_daily_costs_filters_service():
    with SAMPLE.open() as f:
        data = json.load(f)
    ec2 = parse_daily_costs(data["daily_by_service"], "Amazon Elastic Compute Cloud - Compute")
    assert len(ec2) >= 1
    assert all(r["service"] == "Amazon Elastic Compute Cloud - Compute" for r in ec2)


def test_aggregate_daily_totals():
    with SAMPLE.open() as f:
        data = json.load(f)
    totals = aggregate_daily_totals(data["daily_by_service"])
    assert len(totals) >= 1
    assert "date" in totals[0]
    assert "total_cost_usd" in totals[0]


def test_compute_month_to_date():
    with SAMPLE.open() as f:
        data = json.load(f)
    mtd = compute_month_to_date(data["daily_by_service"])
    assert mtd > 0


def test_parse_cost_explorer_response_structure():
    ce_response = {
        "ResultsByTime": [
            {
                "TimePeriod": {"Start": "2026-06-01", "End": "2026-06-02"},
                "Groups": [
                    {
                        "Keys": ["Amazon EC2"],
                        "Metrics": {"UnblendedCost": {"Amount": "10.50", "Unit": "USD"}},
                    }
                ],
            }
        ]
    }
    parsed = parse_cost_explorer_response(ce_response)
    assert "daily_by_service" in parsed
    assert parsed["daily_by_service"][0]["cost_usd"] == 10.50
