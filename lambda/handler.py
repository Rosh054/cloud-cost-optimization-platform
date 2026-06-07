"""AWS Lambda entry point for scheduled cost collection."""

from __future__ import annotations

import json
import logging
import traceback

from cost_platform.config import Config
from cost_platform.runner import run_scan

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event: dict, context: object) -> dict:
    """EventBridge scheduled handler."""
    try:
        config = Config.from_env()
        config.mode = "aws-live"
        result = run_scan(config, persist_s3=bool(config.s3_bucket))

        recs = [r.to_dict() for r in result.recommendations]
        summary = {
            "status": "success",
            "mode": result.mode,
            "scan_date": result.scan_date,
            "recommendation_count": len(recs),
            "month_to_date_usd": result.cost_data.get("month_to_date_usd"),
            "severity_counts": _count_by_severity(recs),
        }
        logger.info("Collector summary: %s", json.dumps(summary))

        return {"statusCode": 200, "body": json.dumps(summary)}
    except Exception as exc:
        logger.error("Collector failed: %s", exc)
        logger.error(traceback.format_exc())
        return {
            "statusCode": 500,
            "body": json.dumps({"status": "error", "message": str(exc)}),
        }


def _count_by_severity(recs: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in recs:
        sev = r.get("severity", "unknown")
        counts[sev] = counts.get(sev, 0) + 1
    return counts
