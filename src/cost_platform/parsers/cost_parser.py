"""Parse Cost Explorer API responses."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any


def parse_cost_explorer_response(response: dict[str, Any]) -> dict[str, Any]:
    """Normalize a Cost Explorer GetCostAndUsage response."""
    results_by_time = response.get("ResultsByTime", [])
    daily_by_service: list[dict[str, Any]] = []
    daily_by_account: list[dict[str, Any]] = []
    daily_by_usage_type: list[dict[str, Any]] = []
    total_by_service: dict[str, float] = defaultdict(float)

    for period in results_by_time:
        period_start = period.get("TimePeriod", {}).get("Start", "")
        groups = period.get("Groups", [])

        if groups:
            for group in groups:
                keys = group.get("Keys", [])
                amount = float(group.get("Metrics", {}).get("UnblendedCost", {}).get("Amount", 0))
                if not keys:
                    continue
                key0 = keys[0]
                if key0.startswith("arn:") or len(keys) == 1 and keys[0].isdigit():
                    daily_by_account.append(
                        {"date": period_start, "account_id": key0, "cost_usd": amount}
                    )
                elif "UsageType" in str(group.get("Keys")):
                    daily_by_usage_type.append(
                        {
                            "date": period_start,
                            "usage_type": key0,
                            "cost_usd": amount,
                        }
                    )
                else:
                    daily_by_service.append(
                        {"date": period_start, "service": key0, "cost_usd": amount}
                    )
                    total_by_service[key0] += amount
        else:
            total = float(
                period.get("Total", {}).get("UnblendedCost", {}).get("Amount", 0)
            )
            daily_by_service.append(
                {"date": period_start, "service": "Total", "cost_usd": total}
            )

    return {
        "daily_by_service": daily_by_service,
        "daily_by_account": daily_by_account,
        "daily_by_usage_type": daily_by_usage_type,
        "total_by_service": dict(total_by_service),
    }


def parse_daily_costs(
    daily_records: list[dict[str, Any]], service: str | None = None
) -> list[dict[str, Any]]:
    """Filter and sort daily cost records."""
    filtered = daily_records
    if service:
        filtered = [r for r in daily_records if r.get("service") == service]
    return sorted(filtered, key=lambda r: r.get("date", ""))


def compute_month_to_date(
    daily_records: list[dict[str, Any]], as_of: date | None = None
) -> float:
    """Sum costs for the current month from daily service records."""
    ref = as_of or date.today()
    month_prefix = ref.strftime("%Y-%m")
    return sum(
        r.get("cost_usd", 0)
        for r in daily_records
        if str(r.get("date", "")).startswith(month_prefix)
    )


def aggregate_daily_totals(daily_by_service: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate per-day total spend across services."""
    by_date: dict[str, float] = defaultdict(float)
    for record in daily_by_service:
        svc = record.get("service", "")
        if svc == "Total":
            continue
        by_date[record["date"]] += record.get("cost_usd", 0)
    return [{"date": d, "total_cost_usd": c} for d, c in sorted(by_date.items())]
