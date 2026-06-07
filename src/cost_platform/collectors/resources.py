"""Resource metadata collection (EBS, S3, snapshots)."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import boto3

from cost_platform.config import Config

logger = logging.getLogger(__name__)

SAMPLE_DATA_DIR = Path(__file__).resolve().parents[3] / "sample_data"


def load_demo_resources_data() -> dict[str, Any]:
    path = SAMPLE_DATA_DIR / "resources.json"
    with path.open() as f:
        return json.load(f)


def _collect_ebs_volumes(ec2: Any) -> list[dict[str, Any]]:
    volumes = ec2.describe_volumes()
    results: list[dict[str, Any]] = []
    for vol in volumes.get("Volumes", []):
        attachments = vol.get("Attachments", [])
        results.append(
            {
                "volume_id": vol["VolumeId"],
                "size_gb": vol.get("Size"),
                "volume_type": vol.get("VolumeType"),
                "state": vol.get("State"),
                "attached": len(attachments) > 0,
                "attached_to": attachments[0]["InstanceId"] if attachments else None,
                "create_time": vol.get("CreateTime", datetime.now(timezone.utc)).isoformat()
                if hasattr(vol.get("CreateTime"), "isoformat")
                else str(vol.get("CreateTime", "")),
            }
        )
    return results


def _collect_ebs_snapshots(ec2: Any) -> list[dict[str, Any]]:
    snapshots = ec2.describe_snapshots(OwnerIds=["self"])
    results: list[dict[str, Any]] = []
    for snap in snapshots.get("Snapshots", []):
        start = snap.get("StartTime")
        results.append(
            {
                "snapshot_id": snap["SnapshotId"],
                "volume_id": snap.get("VolumeId"),
                "size_gb": snap.get("VolumeSize"),
                "start_time": start.isoformat() if hasattr(start, "isoformat") else str(start),
                "description": snap.get("Description", ""),
            }
        )
    return results


def _collect_s3_buckets(s3: Any) -> list[dict[str, Any]]:
    buckets = s3.list_buckets()
    results: list[dict[str, Any]] = []
    for bucket in buckets.get("Buckets", []):
        name = bucket["Name"]
        has_lifecycle = False
        size_bytes: int | None = None
        try:
            s3.get_bucket_lifecycle_configuration(Bucket=name)
            has_lifecycle = True
        except s3.exceptions.ClientError:
            has_lifecycle = False
        try:
            cw = boto3.client("cloudwatch", region_name="us-east-1")
            metrics = cw.get_metric_statistics(
                Namespace="AWS/S3",
                MetricName="BucketSizeBytes",
                Dimensions=[
                    {"Name": "BucketName", "Value": name},
                    {"Name": "StorageType", "Value": "StandardStorage"},
                ],
                StartTime=datetime.now(timezone.utc).replace(day=1),
                EndTime=datetime.now(timezone.utc),
                Period=86400,
                Statistics=["Average"],
            )
            dps = metrics.get("Datapoints", [])
            if dps:
                size_bytes = int(dps[0].get("Average", 0))
        except Exception:
            logger.debug("Could not fetch S3 size for %s", name)
        results.append(
            {
                "bucket_name": name,
                "creation_date": bucket.get("CreationDate", "").isoformat()
                if hasattr(bucket.get("CreationDate"), "isoformat")
                else str(bucket.get("CreationDate", "")),
                "has_lifecycle_policy": has_lifecycle,
                "size_bytes": size_bytes,
            }
        )
    return results


def collect_resources_data(config: Config) -> dict[str, Any]:
    """Collect EBS/S3 resource metadata from AWS or demo fixtures."""
    if config.mode == "demo-seeded":
        data = load_demo_resources_data()
        data["source"] = "demo-seeded"
        return data

    ec2 = boto3.client("ec2", region_name=config.region)
    s3 = boto3.client("s3", region_name=config.region)

    return {
        "source": "aws-live",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "ebs_volumes": _collect_ebs_volumes(ec2),
        "ebs_snapshots": _collect_ebs_snapshots(ec2),
        "s3_buckets": _collect_s3_buckets(s3),
    }
