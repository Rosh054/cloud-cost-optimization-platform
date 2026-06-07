"""Cost Explorer data collection."""

from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import boto3

from cost_platform.config import Config
from cost_platform.parsers.cost_parser import (
    aggregate_daily_totals,
    compute_month_to_date,
    parse_cost_explorer_response,
)

logger = logging.getLogger(__name__)

SAMPLE_DATA_DIR = Path(__file__).resolve().parents[3] / "sample_data"


def load_demo_cost_data() -> dict[str, Any]:
    """Load synthetic cost data for demo mode."""
    path = SAMPLE_DATA_DIR / "cost.json"
    with path.open() as f:
        return json.load(f)


def _fetch_cost_and_usage(
    ce_client: Any,
    start: str,
    end: str,
    granularity: str,
    group_by: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {
        "TimePeriod": {"Start": start, "End": end},
        "Granularity": granularity,
        "Metrics": ["UnblendedCost"],
    }
    if group_by:
        params["GroupBy"] = group_by
    return ce_client.get_cost_and_usage(**params)


def collect_cost_data(config: Config, lookback_days: int = 30) -> dict[str, Any]:
    """Collect cost data from Cost Explorer or demo fixtures."""
    if config.mode == "demo-seeded":
        data = load_demo_cost_data()
        data["source"] = "demo-seeded"
        return data

    end = date.today()
    start = end - timedelta(days=lookback_days)
    start_str = start.isoformat()
    end_str = end.isoformat()

    ce = boto3.client("ce", region_name="us-east-1")

    by_service = _fetch_cost_and_usage(
        ce,
        start_str,
        end_str,
        "DAILY",
        [{"Type": "DIMENSION", "Key": "SERVICE"}],
    )
    parsed_service = parse_cost_explorer_response(by_service)

    by_account: dict[str, Any] = {"ResultsByTime": []}
    if config.linked_account_ids:
        by_account = _fetch_cost_and_usage(
            ce,
            start_str,
            end_str,
            "DAILY",
            [{"Type": "DIMENSION", "Key": "LINKED_ACCOUNT"}],
        )
    parsed_account = parse_cost_explorer_response(by_account)

    by_usage = _fetch_cost_and_usage(
        ce,
        start_str,
        end_str,
        "DAILY",
        [{"Type": "DIMENSION", "Key": "USAGE_TYPE"}],
    )
    parsed_usage = parse_cost_explorer_response(by_usage)

    mtd_start = date.today().replace(day=1).isoformat()
    mtd = _fetch_cost_and_usage(ce, mtd_start, end_str, "MONTHLY")
    mtd_amount = float(
        mtd.get("ResultsByTime", [{}])[0]
        .get("Total", {})
        .get("UnblendedCost", {})
        .get("Amount", 0)
    )

    daily_by_service = parsed_service["daily_by_service"]
    return {
        "source": "aws-live",
        "collected_at": end.isoformat(),
        "lookback_days": lookback_days,
        "daily_by_service": daily_by_service,
        "daily_by_account": parsed_account["daily_by_account"],
        "daily_by_usage_type": parsed_usage["daily_by_usage_type"],
        "total_by_service": parsed_service["total_by_service"],
        "daily_totals": aggregate_daily_totals(daily_by_service),
        "month_to_date_usd": mtd_amount or compute_month_to_date(daily_by_service),
    }
