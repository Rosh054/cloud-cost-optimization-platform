"""Configuration for collector and recommendation engine."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Literal

Mode = Literal["aws-live", "demo-seeded"]


@dataclass
class Thresholds:
    """Thresholds for recommendation rules."""

    ec2_idle_cpu_percent: float = 5.0
    ec2_idle_days: int = 7
    rds_underutil_cpu_percent: float = 10.0
    rds_underutil_days: int = 7
    cost_spike_percent: float = 50.0
    cost_spike_lookback_days: int = 7
    ebs_snapshot_age_days: int = 90
    s3_lifecycle_min_size_gb: float = 100.0
    monthly_spend_alarm_usd: float = 1000.0
    daily_spend_spike_usd: float = 200.0
    recommendation_count_alarm: int = 50


@dataclass
class Config:
    """Runtime configuration."""

    mode: Mode = "demo-seeded"
    region: str = "us-east-1"
    s3_bucket: str = ""
    data_prefix: str = "raw"
    processed_prefix: str = "processed"
    thresholds: Thresholds = field(default_factory=Thresholds)
    linked_account_ids: list[str] = field(default_factory=list)

    @classmethod
    def from_env(cls) -> Config:
        mode_raw = os.environ.get("COST_PLATFORM_MODE", "demo-seeded")
        mode: Mode = "aws-live" if mode_raw == "aws-live" else "demo-seeded"
        linked = os.environ.get("LINKED_ACCOUNT_IDS", "")
        return cls(
            mode=mode,
            region=os.environ.get("AWS_REGION", "us-east-1"),
            s3_bucket=os.environ.get("S3_BUCKET", ""),
            data_prefix=os.environ.get("DATA_PREFIX", "raw"),
            processed_prefix=os.environ.get("PROCESSED_PREFIX", "processed"),
            linked_account_ids=[a.strip() for a in linked.split(",") if a.strip()],
        )
