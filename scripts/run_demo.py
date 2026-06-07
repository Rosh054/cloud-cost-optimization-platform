#!/usr/bin/env python3
"""Run local demo: load sample data, generate recommendations and report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cost_platform.config import Config
from cost_platform.runner import run_scan

REPORTS_DIR = ROOT / "reports"


def _format_report(result) -> str:
    recs = result.recommendations
    cost = result.cost_data
    metrics = result.metrics_data
    resources = result.resources_data

    idle_ec2 = sum(
        1
        for i in metrics.get("ec2", [])
        if (i.get("avg_cpu_percent") or 100) < 5
    )
    under_rds = sum(
        1
        for r in metrics.get("rds", [])
        if (r.get("avg_cpu_percent") or 100) < 10
    )
    unattached = sum(
        1 for v in resources.get("ebs_volumes", []) if not v.get("attached")
    )
    est_savings = sum(
        r.estimated_savings or 0
        for r in recs
        if r.savings_type == "estimated" and r.estimated_savings
    )

    lines = [
        "# Cost Optimization Report (Demo Mode)",
        "",
        "> **Synthetic data** — metrics below are from `sample_data/`, not a live AWS account.",
        "",
        f"- **Scan date:** {result.scan_date}",
        f"- **Mode:** {result.mode}",
        f"- **Month-to-date spend (simulated):** ${cost.get('month_to_date_usd', 0):,.2f}",
        f"- **Recommendations generated:** {len(recs)}",
        f"- **Idle EC2 instances:** {idle_ec2}",
        f"- **Underutilized RDS instances:** {under_rds}",
        f"- **Unattached EBS volumes:** {unattached}",
        f"- **Estimated monthly savings (partial, demo):** ${est_savings:,.2f}",
        "",
        "## Top recommendations",
        "",
    ]

    for i, rec in enumerate(recs[:10], 1):
        savings = (
            f"${rec.estimated_savings:.2f}/mo ({rec.savings_type})"
            if rec.estimated_savings is not None
            else rec.savings_type
        )
        lines.extend(
            [
                f"### {i}. [{rec.severity.upper()}] {rec.service} — `{rec.resource_id}`",
                "",
                f"- **Reason:** {rec.reason}",
                f"- **Action:** {rec.recommendation_text}",
                f"- **Savings:** {savings}",
                f"- **Confidence:** {rec.confidence}",
                "",
            ]
        )

    if len(recs) > 10:
        lines.append(f"_… and {len(recs) - 10} more recommendations._")
        lines.append("")

    lines.extend(
        [
            "## Cost by service (lookback)",
            "",
        ]
    )
    for svc, amt in sorted(
        cost.get("total_by_service", {}).items(), key=lambda x: -x[1]
    ):
        lines.append(f"- {svc}: ${amt:,.2f}")

    return "\n".join(lines) + "\n"


def main() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    config = Config(mode="demo-seeded")
    result = run_scan(config, persist_s3=False)

    report_path = REPORTS_DIR / "recommendations.md"
    report_path.write_text(_format_report(result))

    json_path = REPORTS_DIR / "scan_result.json"
    json_path.write_text(json.dumps(result.to_dict(), indent=2, default=str))

    print(f"Demo complete. Report: {report_path}")
    print(f"JSON output: {json_path}")
    print(f"Recommendations: {len(result.recommendations)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
