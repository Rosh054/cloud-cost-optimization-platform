"""Recommendation engine for cost optimization."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from cost_platform.config import Config, Thresholds
from cost_platform.models import Recommendation

logger = logging.getLogger(__name__)

RECOMMENDATION_SCHEMA_KEYS = {
    "resource_id",
    "service",
    "severity",
    "reason",
    "estimated_savings",
    "savings_type",
    "confidence",
    "recommendation_text",
    "generated_at",
}


def validate_recommendation_schema(rec: dict[str, Any]) -> bool:
    """Verify a recommendation dict contains required fields."""
    return RECOMMENDATION_SCHEMA_KEYS.issubset(rec.keys())


class RecommendationEngine:
    """Generate cost optimization recommendations from scan data."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config()
        self.thresholds = self.config.thresholds

    def generate(
        self,
        cost_data: dict[str, Any],
        metrics_data: dict[str, Any],
        resources_data: dict[str, Any],
    ) -> list[Recommendation]:
        """Run all recommendation rules."""
        recommendations: list[Recommendation] = []
        recommendations.extend(self._idle_ec2(metrics_data))
        recommendations.extend(self._underutilized_rds(metrics_data))
        recommendations.extend(self._unattached_ebs(resources_data))
        recommendations.extend(self._old_ebs_snapshots(resources_data))
        recommendations.extend(self._s3_lifecycle_opportunities(resources_data))
        recommendations.extend(self._cost_spikes(cost_data))
        recommendations.extend(self._top_spend_services(cost_data))
        logger.info("Generated %d recommendations", len(recommendations))
        return recommendations

    def _idle_ec2(self, metrics_data: dict[str, Any]) -> list[Recommendation]:
        results: list[Recommendation] = []
        for inst in metrics_data.get("ec2", []):
            avg = inst.get("avg_cpu_percent")
            if avg is None:
                continue
            if avg < self.thresholds.ec2_idle_cpu_percent:
                iid = inst["resource_id"]
                itype = inst.get("instance_type", "unknown")
                results.append(
                    Recommendation(
                        resource_id=iid,
                        service="EC2",
                        severity="high" if avg < 2 else "medium",
                        reason=(
                            f"Average CPU {avg:.1f}% over {inst.get('lookback_days', 7)} days "
                            f"(threshold: {self.thresholds.ec2_idle_cpu_percent}%)"
                        ),
                        estimated_savings=None,
                        savings_type="manual_review_required",
                        confidence="medium",
                        recommendation_text=(
                            f"Review instance {iid} ({itype}) for stop/terminate or rightsizing. "
                            "Estimate savings after confirming instance hourly cost."
                        ),
                    )
                )
        return results

    def _underutilized_rds(self, metrics_data: dict[str, Any]) -> list[Recommendation]:
        results: list[Recommendation] = []
        for db in metrics_data.get("rds", []):
            avg = db.get("avg_cpu_percent")
            if avg is None:
                continue
            if avg < self.thresholds.rds_underutil_cpu_percent:
                db_id = db["resource_id"]
                results.append(
                    Recommendation(
                        resource_id=db_id,
                        service="RDS",
                        severity="medium",
                        reason=(
                            f"Average CPU {avg:.1f}% over {db.get('lookback_days', 7)} days "
                            f"(threshold: {self.thresholds.rds_underutil_cpu_percent}%)"
                        ),
                        estimated_savings=None,
                        savings_type="manual_review_required",
                        confidence="medium",
                        recommendation_text=(
                            f"Consider downsizing RDS instance {db_id} "
                            f"({db.get('instance_class', 'unknown')})."
                        ),
                    )
                )
        return results

    def _unattached_ebs(self, resources_data: dict[str, Any]) -> list[Recommendation]:
        results: list[Recommendation] = []
        for vol in resources_data.get("ebs_volumes", []):
            if not vol.get("attached") and vol.get("state") == "available":
                size = vol.get("size_gb", 0) or 0
                # gp3 ~$0.08/GB-month (us-east-1 list price; mark estimated)
                est = round(size * 0.08, 2) if size else None
                results.append(
                    Recommendation(
                        resource_id=vol["volume_id"],
                        service="EBS",
                        severity="high",
                        reason="EBS volume is unattached and in available state",
                        estimated_savings=est,
                        savings_type="estimated" if est else "manual_review_required",
                        confidence="high" if est else "manual_review_required",
                        recommendation_text=(
                            f"Delete or snapshot-then-delete unattached volume "
                            f"{vol['volume_id']} ({size} GB)."
                        ),
                    )
                )
        return results

    def _old_ebs_snapshots(self, resources_data: dict[str, Any]) -> list[Recommendation]:
        results: list[Recommendation] = []
        cutoff_days = self.thresholds.ebs_snapshot_age_days
        now = datetime.now(timezone.utc)

        for snap in resources_data.get("ebs_snapshots", []):
            start_str = snap.get("start_time", "")
            try:
                start = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
            except ValueError:
                continue
            age_days = (now - start).days
            if age_days >= cutoff_days:
                size = snap.get("size_gb", 0) or 0
                est = round(size * 0.05, 2) if size else None
                results.append(
                    Recommendation(
                        resource_id=snap["snapshot_id"],
                        service="EBS",
                        severity="low",
                        reason=f"Snapshot is {age_days} days old (threshold: {cutoff_days})",
                        estimated_savings=est,
                        savings_type="estimated" if est else "manual_review_required",
                        confidence="medium",
                        recommendation_text=(
                            f"Review snapshot {snap['snapshot_id']} for deletion if no longer needed."
                        ),
                    )
                )
        return results

    def _s3_lifecycle_opportunities(
        self, resources_data: dict[str, Any]
    ) -> list[Recommendation]:
        results: list[Recommendation] = []
        min_bytes = self.thresholds.s3_lifecycle_min_size_gb * 1024**3
        for bucket in resources_data.get("s3_buckets", []):
            if bucket.get("has_lifecycle_policy"):
                continue
            size = bucket.get("size_bytes")
            if size is None:
                continue
            if size >= min_bytes:
                name = bucket["bucket_name"]
                size_gb = round(size / 1024**3, 1)
                results.append(
                    Recommendation(
                        resource_id=name,
                        service="S3",
                        severity="medium",
                        reason=(
                            f"Bucket {name} is {size_gb} GB with no lifecycle policy "
                            f"(threshold: {self.thresholds.s3_lifecycle_min_size_gb} GB)"
                        ),
                        estimated_savings=None,
                        savings_type="manual_review_required",
                        confidence="medium",
                        recommendation_text=(
                            f"Add S3 lifecycle rules to transition or expire objects in {name}."
                        ),
                    )
                )
        return results

    def _cost_spikes(self, cost_data: dict[str, Any]) -> list[Recommendation]:
        results: list[Recommendation] = []
        daily = cost_data.get("daily_by_service", [])
        if not daily:
            return results

        by_date_service: dict[str, dict[str, float]] = {}
        for row in daily:
            d = row["date"]
            svc = row.get("service", "Unknown")
            if svc == "Total":
                continue
            by_date_service.setdefault(d, {})[svc] = row.get("cost_usd", 0)

        dates = sorted(by_date_service.keys())
        if len(dates) < 2:
            return results

        lookback = self.thresholds.cost_spike_lookback_days
        recent_dates = dates[-lookback:] if len(dates) >= lookback else dates

        for svc in cost_data.get("total_by_service", {}):
            costs = [
                by_date_service.get(d, {}).get(svc, 0)
                for d in recent_dates
                if svc in by_date_service.get(d, {})
            ]
            if len(costs) < 2:
                continue
            avg = sum(costs[:-1]) / max(len(costs) - 1, 1)
            latest = costs[-1]
            if avg > 0 and latest > avg * (1 + self.thresholds.cost_spike_percent / 100):
                pct = ((latest - avg) / avg) * 100
                results.append(
                    Recommendation(
                        resource_id=svc,
                        service="CostExplorer",
                        severity="high" if pct > 100 else "medium",
                        reason=(
                            f"Daily spend for {svc} spiked to ${latest:.2f} "
                            f"({pct:.0f}% above {lookback}-day average ${avg:.2f})"
                        ),
                        estimated_savings=None,
                        savings_type="manual_review_required",
                        confidence="high",
                        recommendation_text=(
                            f"Investigate {svc} cost spike on {recent_dates[-1]}."
                        ),
                    )
                )
        return results

    def _top_spend_services(self, cost_data: dict[str, Any]) -> list[Recommendation]:
        results: list[Recommendation] = []
        totals = cost_data.get("total_by_service", {})
        if not totals:
            return results
        sorted_svcs = sorted(totals.items(), key=lambda x: x[1], reverse=True)[:3]
        for svc, amount in sorted_svcs:
            results.append(
                Recommendation(
                    resource_id=svc,
                    service="CostExplorer",
                    severity="low",
                    reason=f"{svc} contributed ${amount:.2f} over the lookback period",
                    estimated_savings=None,
                    savings_type="manual_review_required",
                    confidence="high",
                    recommendation_text=(
                        f"Review {svc} usage for rightsizing, reserved capacity, or Savings Plans."
                    ),
                )
            )
        return results
