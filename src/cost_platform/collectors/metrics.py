"""CloudWatch utilization metrics collection."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import boto3

from cost_platform.config import Config
from cost_platform.parsers.metric_parser import (
    parse_ec2_cpu_metrics,
    parse_lambda_metrics,
    parse_rds_cpu_metrics,
)

logger = logging.getLogger(__name__)

SAMPLE_DATA_DIR = Path(__file__).resolve().parents[3] / "sample_data"


def load_demo_metrics_data() -> dict[str, Any]:
    path = SAMPLE_DATA_DIR / "metrics.json"
    with path.open() as f:
        return json.load(f)


def _get_metric_statistics(
    cw: Any,
    namespace: str,
    metric_name: str,
    dimensions: list[dict[str, str]],
    days: int,
    stat: str = "Average",
) -> list[dict[str, Any]]:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    resp = cw.get_metric_statistics(
        Namespace=namespace,
        MetricName=metric_name,
        Dimensions=dimensions,
        StartTime=start,
        EndTime=end,
        Period=86400,
        Statistics=[stat, "Maximum"] if stat == "Average" else [stat],
    )
    return resp.get("Datapoints", [])


def _collect_ec2_metrics(ec2: Any, cw: Any, days: int) -> list[dict[str, Any]]:
    instances = ec2.describe_instances(
        Filters=[{"Name": "instance-state-name", "Values": ["running"]}]
    )
    results: list[dict[str, Any]] = []
    for reservation in instances.get("Reservations", []):
        for inst in reservation.get("Instances", []):
            iid = inst["InstanceId"]
            dps = _get_metric_statistics(
                cw,
                "AWS/EC2",
                "CPUUtilization",
                [{"Name": "InstanceId", "Value": iid}],
                days,
            )
            parsed = parse_ec2_cpu_metrics(iid, dps, days)
            parsed["instance_type"] = inst.get("InstanceType")
            parsed["state"] = inst.get("State", {}).get("Name")
            results.append(parsed)
    return results


def _collect_rds_metrics(rds: Any, cw: Any, days: int) -> list[dict[str, Any]]:
    dbs = rds.describe_db_instances()
    results: list[dict[str, Any]] = []
    for db in dbs.get("DBInstances", []):
        db_id = db["DBInstanceIdentifier"]
        dps = _get_metric_statistics(
            cw,
            "AWS/RDS",
            "CPUUtilization",
            [{"Name": "DBInstanceIdentifier", "Value": db_id}],
            days,
        )
        parsed = parse_rds_cpu_metrics(db_id, dps, days)
        parsed["instance_class"] = db.get("DBInstanceClass")
        parsed["engine"] = db.get("Engine")
        results.append(parsed)
    return results


def _collect_lambda_metrics(lam: Any, cw: Any, days: int) -> list[dict[str, Any]]:
    functions = lam.list_functions()
    results: list[dict[str, Any]] = []
    for fn in functions.get("Functions", []):
        name = fn["FunctionName"]
        inv = _get_metric_statistics(
            cw,
            "AWS/Lambda",
            "Invocations",
            [{"Name": "FunctionName", "Value": name}],
            days,
            stat="Sum",
        )
        err = _get_metric_statistics(
            cw,
            "AWS/Lambda",
            "Errors",
            [{"Name": "FunctionName", "Value": name}],
            days,
            stat="Sum",
        )
        dur = _get_metric_statistics(
            cw,
            "AWS/Lambda",
            "Duration",
            [{"Name": "FunctionName", "Value": name}],
            days,
        )
        results.append(parse_lambda_metrics(name, inv, err, dur))
    return results


def collect_metrics_data(config: Config, lookback_days: int = 7) -> dict[str, Any]:
    """Collect utilization metrics from CloudWatch or demo fixtures."""
    if config.mode == "demo-seeded":
        data = load_demo_metrics_data()
        data["source"] = "demo-seeded"
        return data

    ec2 = boto3.client("ec2", region_name=config.region)
    rds = boto3.client("rds", region_name=config.region)
    lam = boto3.client("lambda", region_name=config.region)
    cw = boto3.client("cloudwatch", region_name=config.region)

    return {
        "source": "aws-live",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "lookback_days": lookback_days,
        "ec2": _collect_ec2_metrics(ec2, cw, lookback_days),
        "rds": _collect_rds_metrics(rds, cw, lookback_days),
        "lambda": _collect_lambda_metrics(lam, cw, lookback_days),
    }
