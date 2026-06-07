"""Orchestrate a full cost optimization scan."""

from __future__ import annotations

import logging
from datetime import date

from cost_platform.collectors import collect_cost_data, collect_metrics_data, collect_resources_data
from cost_platform.config import Config
from cost_platform.models import ScanResult
from cost_platform.recommendations import RecommendationEngine
from cost_platform.storage.s3_writer import store_scan_results

logger = logging.getLogger(__name__)


def run_scan(config: Config | None = None, persist_s3: bool = False) -> ScanResult:
    """Run cost/metrics collection and recommendation generation."""
    cfg = config or Config.from_env()
    logger.info("Starting scan in mode=%s region=%s", cfg.mode, cfg.region)

    cost_data = collect_cost_data(cfg)
    metrics_data = collect_metrics_data(cfg)
    resources_data = collect_resources_data(cfg)

    engine = RecommendationEngine(cfg)
    recommendations = engine.generate(cost_data, metrics_data, resources_data)

    scan_date = date.today().isoformat()
    result = ScanResult(
        mode=cfg.mode,
        scan_date=scan_date,
        cost_data=cost_data,
        metrics_data=metrics_data,
        resources_data=resources_data,
        recommendations=recommendations,
    )

    if persist_s3 and cfg.s3_bucket:
        store_scan_results(
            bucket=cfg.s3_bucket,
            cost_data=cost_data,
            metrics_data={**metrics_data, "resources": resources_data},
            recommendations=[r.to_dict() for r in recommendations],
            raw_prefix=cfg.data_prefix,
            processed_prefix=cfg.processed_prefix,
            region=cfg.region,
        )

    logger.info(
        "Scan complete: %d recommendations (mode=%s)",
        len(recommendations),
        cfg.mode,
    )
    return result
