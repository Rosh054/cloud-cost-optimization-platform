# Cost Optimization Strategy

## Philosophy

This platform prioritizes **actionable, explainable recommendations** over aggressive auto-remediation. Every finding includes a reason, severity, and confidence level. Savings estimates use list-price approximations only when the math is straightforward (e.g., unattached EBS volume size × $/GB-month); otherwise findings are flagged `manual_review_required`.

## Recommendation rules

### 1. Idle EC2 instances

**Signal:** Average `CPUUtilization` below threshold (default 5%) over N days (default 7).

**Action:** Review for stop, terminate, or rightsizing.

**Tradeoff:** Low CPU does not always mean idle — batch jobs, memory-bound workloads, or passive standby instances may legitimately show low CPU. Always verify workload type before terminating.

**Well-Architected:** Cost Optimization — decommission resources, implement cloud financial management.

### 2. Underutilized RDS instances

**Signal:** Average RDS `CPUUtilization` below threshold (default 10%) over 7 days.

**Action:** Consider instance class downgrade or Aurora Serverless.

**Tradeoff:** RDS CPU is one dimension; IOPS, connections, and memory pressure matter. Downgrading without buffer risks performance regressions.

### 3. Unattached EBS volumes

**Signal:** Volume state `available` with no attachments.

**Action:** Snapshot (if needed) then delete.

**Savings:** Estimated at ~$0.08/GB-month for gp3 (us-east-1 list price). Marked `estimated`.

### 4. Old EBS snapshots

**Signal:** Snapshot age exceeds threshold (default 90 days).

**Action:** Review retention policy; delete stale snapshots.

**Tradeoff:** Compliance and DR requirements may mandate long retention.

### 5. S3 lifecycle opportunities

**Signal:** Bucket size ≥ 100 GB (configurable) with no lifecycle policy.

**Action:** Add transition rules (Standard → IA → Glacier) or expiration for logs.

**Tradeoff:** Retrieval costs and access patterns must be understood before transitioning storage class.

### 6. Cost spikes by service

**Signal:** Latest daily spend for a service exceeds lookback average by configurable percentage (default 50%).

**Action:** Investigate usage change, misconfiguration, or new resource deployment.

**Well-Architected:** Cost Optimization — analyze spend patterns; Cost Anomaly Detection complements this rule.

### 7. Top spend services

**Signal:** Top 3 services by total lookback spend.

**Action:** Review for Reserved Instances, Savings Plans, rightsizing, or architectural changes.

## Severity model

| Severity | Typical triggers |
|----------|------------------|
| critical | Reserved for future auto-escalation (e.g., runaway spend) |
| high | Unattached EBS, large cost spikes, very idle EC2 (< 2% CPU) |
| medium | Moderate idle EC2, underutilized RDS, S3 lifecycle gaps |
| low | Old snapshots, top-spend awareness items |

## Confidence model

| Confidence | Meaning |
|------------|---------|
| high | Strong signal, clear action (unattached EBS, cost spike math) |
| medium | Utilization-based; needs workload context |
| low | Informational (top spend) |
| manual_review_required | Cannot estimate savings reliably |

## Threshold tuning

Adjust in `src/cost_platform/config.py` or via environment variables (future). Start conservative — false positives erode trust faster than missed savings.

## AWS Well-Architected Cost Optimization lens

This project maps to these best practices:

1. **Practice Cloud Financial Management** — daily scans, dashboards, MTD tracking.
2. **Expenditure and Usage Awareness** — Cost Explorer integration, service breakdown.
3. **Decommission Resources** — idle EC2, unattached EBS detection.
4. **Evaluate Cost When Selecting Services** — rightsizing signals for RDS/EC2.
5. **Manage Demand and Supply Resources** — utilization-driven recommendations.

## What this platform does NOT do

- Auto-delete resources (by design).
- Replace AWS Cost Anomaly Detection or Compute Optimizer (complements them).
- Guarantee savings numbers suitable for finance sign-off without manual validation.
