# Cloud Cost Optimization Metrics

> Fill in after running `aws-live` scan or local `make demo`. Do not invent values.

## Account scan

- AWS region:
- Scan date:
- Services analyzed:
- Idle resources identified:
- Underutilized resources identified:
- Unattached EBS volumes:
- Cost spikes detected:
- Estimated monthly savings:
- Highest cost service:
- Dashboard generated: yes/no

## Demo mode

_Source: `make demo` on 2026-06-06 using `sample_data/` (synthetic, not live AWS). Report: `reports/recommendations.md`._

- Synthetic resources analyzed: 11 (3 EC2, 2 RDS, 2 Lambda, 3 EBS volumes, 2 EBS snapshots, 3 S3 buckets)
- Recommendations generated: 12
- Simulated monthly savings: $13.60 (EBS unattached volumes + old snapshot only; EC2/RDS/S3 marked `manual_review_required`)

### Demo breakdown

| Finding | Count |
|---------|-------|
| Idle EC2 (CPU < 5%) | 2 |
| Underutilized RDS (CPU < 10%) | 1 |
| Unattached EBS volumes | 2 |
| Old EBS snapshots (> 90 days) | 1 |
| S3 lifecycle opportunities | 2 |
| Cost spikes detected | 1 |
| Top-spend awareness items | 3 |

- Simulated month-to-date spend: $2,847.52
- Highest cost service (lookback): Amazon Elastic Compute Cloud - Compute ($431.90)
- Dashboard generated: yes (`dashboard/index.html`)

## Notes

- Demo metrics come from `sample_data/` and are labeled **synthetic**.
- Live metrics require Cost Explorer enabled (account age > 24h) and appropriate IAM permissions.
- Estimated savings marked `manual_review_required` need instance pricing lookup before quoting on a resume.
