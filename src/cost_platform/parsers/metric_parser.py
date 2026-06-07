"""Parse CloudWatch metric responses."""

from __future__ import annotations

from typing import Any


def _avg_datapoints(datapoints: list[dict[str, Any]], key: str = "Average") -> float | None:
    values = [dp.get(key) for dp in datapoints if dp.get(key) is not None]
    if not values:
        return None
    return sum(values) / len(values)


def parse_ec2_cpu_metrics(
    instance_id: str, datapoints: list[dict[str, Any]], days: int
) -> dict[str, Any]:
    """Parse EC2 CPUUtilization datapoints."""
    avg = _avg_datapoints(datapoints)
    max_val = max((dp.get("Maximum", 0) or 0) for dp in datapoints) if datapoints else None
    return {
        "resource_id": instance_id,
        "resource_type": "ec2",
        "metric": "CPUUtilization",
        "avg_cpu_percent": avg,
        "max_cpu_percent": max_val,
        "datapoint_count": len(datapoints),
        "lookback_days": days,
    }


def parse_rds_cpu_metrics(
    db_id: str, datapoints: list[dict[str, Any]], days: int
) -> dict[str, Any]:
    """Parse RDS CPUUtilization datapoints."""
    avg = _avg_datapoints(datapoints)
    return {
        "resource_id": db_id,
        "resource_type": "rds",
        "metric": "CPUUtilization",
        "avg_cpu_percent": avg,
        "datapoint_count": len(datapoints),
        "lookback_days": days,
    }


def parse_lambda_metrics(
    function_name: str,
    invocations: list[dict[str, Any]],
    errors: list[dict[str, Any]],
    duration: list[dict[str, Any]],
) -> dict[str, Any]:
    """Parse Lambda invocation, error, and duration metrics."""
    total_invocations = sum(dp.get("Sum", 0) or 0 for dp in invocations)
    total_errors = sum(dp.get("Sum", 0) or 0 for dp in errors)
    avg_duration = _avg_datapoints(duration, key="Average")
    return {
        "resource_id": function_name,
        "resource_type": "lambda",
        "invocations": int(total_invocations),
        "errors": int(total_errors),
        "avg_duration_ms": avg_duration,
    }
