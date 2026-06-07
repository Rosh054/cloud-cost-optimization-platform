"""S3 storage helpers for the data lake."""

from __future__ import annotations

import json
import logging
from datetime import date
from typing import Any

import boto3

logger = logging.getLogger(__name__)


def _partition_path(prefix: str, subpath: str, scan_date: date | None = None) -> str:
    d = scan_date or date.today()
    return (
        f"{prefix}/{subpath}/year={d.year}/month={d.month:02d}/day={d.day:02d}"
    )


def write_json_to_s3(
    bucket: str,
    key: str,
    payload: dict[str, Any] | list[Any],
    region: str = "us-east-1",
) -> str:
    """Write JSON payload to S3."""
    s3 = boto3.client("s3", region_name=region)
    body = json.dumps(payload, indent=2, default=str)
    s3.put_object(Bucket=bucket, Key=key, Body=body.encode(), ContentType="application/json")
    uri = f"s3://{bucket}/{key}"
    logger.info("Wrote %s", uri)
    return uri


def store_scan_results(
    bucket: str,
    cost_data: dict[str, Any],
    metrics_data: dict[str, Any],
    recommendations: list[dict[str, Any]],
    raw_prefix: str = "raw",
    processed_prefix: str = "processed",
    region: str = "us-east-1",
    scan_date: date | None = None,
) -> dict[str, str]:
    """Store raw and processed scan data in partitioned S3 paths."""
    d = scan_date or date.today()
    paths: dict[str, str] = {}

    cost_key = f"{_partition_path(raw_prefix, 'cost', d)}/cost.json"
    paths["cost"] = write_json_to_s3(bucket, cost_key, cost_data, region)

    metrics_key = f"{_partition_path(raw_prefix, 'metrics', d)}/metrics.json"
    paths["metrics"] = write_json_to_s3(bucket, metrics_key, metrics_data, region)

    rec_key = f"{_partition_path(processed_prefix, 'recommendations', d)}/recommendations.json"
    paths["recommendations"] = write_json_to_s3(
        bucket, rec_key, {"recommendations": recommendations, "scan_date": d.isoformat()}, region
    )
    return paths
